import customtkinter as ctk
import os
import threading
from tkinter import filedialog, messagebox
from db import Database
from indexer import Indexer
from search_engine import SearchEngine
import json
from watcher import Watcher

# Set theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

CONFIG_FILE = "config.json"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("File Searcher Pro")
        self.geometry("1100x700")
        
        # Configure grid layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Initialize backend
        self.db = Database()
        self.indexer = Indexer(self.db)
        self.search_engine = SearchEngine(self.db)
        self.config = self.load_config()
        self.watcher = None # Reference to watchdog

        # --- Sidebar (Left Panel) ---
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1) # Push bottom items down

        # Title / Brand
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="DOC SEARCHER", font=ctk.CTkFont(family="Roboto", size=24, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(40, 20), sticky="w")
        
        # Stats Dashboard
        self.stats_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="#2B2B2B", corner_radius=10)
        self.stats_frame.grid(row=1, column=0, padx=15, pady=10, sticky="ew")
        
        self.total_docs_label = ctk.CTkLabel(self.stats_frame, text="INDEXED DOCS", font=ctk.CTkFont(size=10, weight="bold"), text_color="gray")
        self.total_docs_label.pack(side="top", pady=(10,0), padx=10, anchor="w")
        
        self.doc_count_var = ctk.StringVar(value="0")
        self.doc_count_display = ctk.CTkLabel(self.stats_frame, textvariable=self.doc_count_var, font=ctk.CTkFont(size=32, weight="bold"), text_color="#3B8ED0")
        self.doc_count_display.pack(side="top", pady=(0,10), padx=10, anchor="w")
        
        self.refresh_stats()

        # Actions
        self.select_folder_btn = ctk.CTkButton(self.sidebar_frame, text="📂 Change Source", height=40, font=ctk.CTkFont(weight="bold"), command=self.select_folder)
        self.select_folder_btn.grid(row=2, column=0, padx=15, pady=(20, 10), sticky="ew")

        self.reindex_btn = ctk.CTkButton(self.sidebar_frame, text="🔄 Refresh Index", height=32, fg_color="transparent", border_width=1, border_color="gray50", text_color=("gray10", "gray90"), hover_color=("gray70", "gray30"), command=self.start_indexing)
        self.reindex_btn.grid(row=3, column=0, padx=15, pady=5, sticky="ew")

        # Filters Section
        self.filter_label = ctk.CTkLabel(self.sidebar_frame, text="FILE TYPES", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray")
        self.filter_label.grid(row=4, column=0, padx=20, pady=(30, 10), sticky="w")

        # Load filter states
        filters = self.config.get("filters", {})
        self.var_docx = ctk.BooleanVar(value=filters.get("docx", True))
        self.var_xlsx = ctk.BooleanVar(value=filters.get("xlsx", True))
        self.var_pptx = ctk.BooleanVar(value=filters.get("pptx", True))
        self.var_doc = ctk.BooleanVar(value=filters.get("doc", True))

        self.create_filter_chk(self.sidebar_frame, "Word (.docx)", self.var_docx, 5)
        self.create_filter_chk(self.sidebar_frame, "Word 97 (.doc)", self.var_doc, 6)
        self.create_filter_chk(self.sidebar_frame, "Excel (.xlsx)", self.var_xlsx, 7)
        self.create_filter_chk(self.sidebar_frame, "PowerPoint (.pptx)", self.var_pptx, 8)

        # Bottom info
        self.current_folder_label = ctk.CTkLabel(self.sidebar_frame, text="No source selected", text_color="gray60", font=ctk.CTkFont(size=10), wraplength=200, justify="left")
        self.current_folder_label.grid(row=9, column=0, padx=20, pady=20, sticky="sw")
        
        # Restore last folder
        last_folder = self.config.get("last_folder", "")
        if last_folder and os.path.exists(last_folder):
            self.current_folder = last_folder
            self.current_folder_label.configure(text=f"Source: {os.path.basename(self.current_folder)}/")
            # Auto-start services
            self.start_watcher(self.current_folder)
            # Auto-index on launch (non-blocking if threaded correctly, but usually good to show UI first)
            # We'll trigger it after a short delay to ensure UI is ready
            self.after(1000, self.start_indexing)

        # --- Main Area (Right Panel) ---
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_frame.grid_rowconfigure(3, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # Header Frame (for Search + Status)
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", pady=(10, 20))
        self.header_frame.grid_columnconfigure(0, weight=1)
        self.header_frame.grid_columnconfigure(1, weight=0)

        # Welcome Text (Left)
        self.welcome_label = ctk.CTkLabel(self.header_frame, text="What are you looking for?", font=ctk.CTkFont(size=28, weight="bold"))
        self.welcome_label.grid(row=0, column=0, sticky="w")
        
        # Mini Status Bar (Right)
        self.status_frame = ctk.CTkFrame(self.header_frame, height=30, fg_color=("gray90", "gray25"), corner_radius=15)
        self.status_frame.grid(row=0, column=1, sticky="e")
        self.status_frame.grid_remove() # Hidden by default
        
        self.status_label = ctk.CTkLabel(self.status_frame, text="", font=ctk.CTkFont(size=12), text_color="gray")
        self.status_label.pack(side="left", padx=(15, 10), pady=2)
        
        self.status_progress = ctk.CTkProgressBar(self.status_frame, width=100, height=8, progress_color="#2b5797")
        self.status_progress.pack(side="right", padx=(0, 15), pady=2)

        self.search_entry = ctk.CTkEntry(self.main_frame, placeholder_text="Type a phrase, name, or filename...", height=50, font=ctk.CTkFont(size=16), border_width=0, corner_radius=15, fg_color=("gray85", "gray20"))
        self.search_entry.grid(row=1, column=0, sticky="ew", pady=(0, 20))
        self.search_entry.bind("<Return>", self.perform_search)
        self.search_entry.bind("<KeyRelease>", self.on_key_release)
        
        # Old Progress Bar (Removed)
        # self.progress_bar = ctk.CTkProgressBar(...)

        # Results List
        self.results_area = ctk.CTkScrollableFrame(self.main_frame, label_text="", fg_color="transparent")
        self.results_area.grid(row=3, column=0, sticky="nsew")
        self.results_area.grid_columnconfigure(0, weight=1)

    def start_watcher(self, path):
        if self.watcher:
            self.watcher.stop()
        try:
            self.watcher = Watcher(self.db, path)
            self.watcher.start()
        except Exception as e:
            print(f"Could not start watcher: {e}")

    def create_filter_chk(self, parent, text, var, row):
        chk = ctk.CTkCheckBox(parent, text=text, variable=var, command=self.save_config, font=ctk.CTkFont(size=13), corner_radius=20)
        chk.grid(row=row, column=0, padx=20, pady=8, sticky="w")

    def refresh_stats(self):
        count = self.db.get_document_count()
        self.doc_count_var.set(f"{count:,}")

    def load_config(self):
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
        return {}

    def save_config(self):
        config = {
            "last_folder": self.current_folder if hasattr(self, 'current_folder') else "",
            "filters": {
                "docx": self.var_docx.get(),
                "xlsx": self.var_xlsx.get(),
                "pptx": self.var_pptx.get(),
                "doc": self.var_doc.get()
            }
        }
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(config, f)
        except Exception as e:
            print(f"Error saving config: {e}")

    def select_folder(self):
        initial_dir = self.current_folder if hasattr(self, 'current_folder') else "/"
        folder = filedialog.askdirectory(initialdir=initial_dir)
        if folder:
            self.current_folder = folder
            self.save_config()
            self.current_folder_label.configure(text=f"Source: {os.path.basename(self.current_folder)}/")
            
            # Start watcher
            self.start_watcher(folder)

            if messagebox.askyesno("Index Now?", "Do you want to scan and index this folder now?"):
                self.start_indexing()

    def start_indexing(self):
        if not hasattr(self, 'current_folder'):
            messagebox.showwarning("No Source", "Please select a folder first.")
            return

        self.status_frame.grid()
        self.status_label.configure(text="Starting Index...")
        self.status_progress.set(0)
        
        # Run callback
        self.indexer.index_directory(self.current_folder, callback=self.update_indexing_status)

    def update_indexing_status(self, state, progress, message=""):
        # Ensure thread safety by valid tkinter call
        self.after(0, lambda: self._safe_update_status(state, progress, message))

    def _safe_update_status(self, state, progress, message):
        if state == "indexing":
            self.status_label.configure(text=message)
            self.status_progress.set(progress / 100)
        elif state == "complete":
            self.status_label.configure(text="Done!")
            self.status_progress.set(1)
            self.refresh_stats()
            # Hide after 3 seconds
            self.after(3000, self.status_frame.grid_remove)

    def on_key_release(self, event):
        """Called when a key is released in the search bar.
        Used to auto-clear results if query is empty.
        """
        query = self.search_entry.get()
        if not query:
            self.clear_results()
            self.welcome_label.configure(text="What are you looking for?")

    def clear_results(self):
        for widget in self.results_area.winfo_children():
            widget.destroy()

    def perform_search(self, event=None):
        query = self.search_entry.get()
        if not query: 
            self.clear_results()
            return
        
        self.welcome_label.configure(text=f"Results for '{query}'")
        
        filters = []
        if self.var_docx.get(): filters.append('.docx')
        if self.var_doc.get(): filters.append('.doc')
        if self.var_xlsx.get(): filters.append('.xlsx')
        if self.var_pptx.get(): filters.append('.pptx')
        
        # Clear results
        self.clear_results()
            
        # Run search
        results = self.search_engine.search(query, filters=filters)
        
        if not results:
            ctk.CTkLabel(self.results_area, text="No matches found.", font=ctk.CTkFont(size=16)).pack(pady=40)
            return
            
        for item in results:
            self.create_result_card(item)

    def create_result_card(self, item):
        # Card Frame
        card = ctk.CTkFrame(self.results_area, fg_color=("gray95", "gray20"), corner_radius=10)
        card.pack(fill="x", padx=5, pady=6)
        
        # Type Indicator Strip (Left)
        if item['type'] in ['.docx', '.doc']:
             type_color = "#2b5797"
        elif item['type'] == '.xlsx':
             type_color = "#217346"
        else: # pptx
             type_color = "#b7472a"
             
        strip = ctk.CTkFrame(card, width=5, height=60, fg_color=type_color, corner_radius=5)
        strip.pack(side="left", fill="y", padx=(0,10))
        
        # Open Button (Right - Pack First to ensure visibility)
        btn = ctk.CTkButton(card, text="OPEN", width=60, height=24, fg_color="transparent", border_width=1, border_color="gray60", text_color=("gray10", "gray90"), command=lambda p=item['path']: self.open_file(p))
        btn.pack(side="right", padx=5)

        # Score Badge (Right - Pack Second)
        score_val = int(item['score'])
        score_color = "#2e7d32" if score_val > 90 else "#f57f17" if score_val > 60 else "#c62828"
        score_frame = ctk.CTkFrame(card, fg_color=score_color, corner_radius=15, height=24)
        score_frame.pack(side="right", padx=10)
        ctk.CTkLabel(score_frame, text=f"{score_val}% Match", font=ctk.CTkFont(size=11, weight="bold"), text_color="white").pack(padx=10, pady=2)
        
        # Details (Fill Remaining Space)
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True, padx=5, pady=8)
        
        # Title
        title_lbl = ctk.CTkLabel(info_frame, text=item['filename'], font=ctk.CTkFont(size=15, weight="bold"), anchor="w")
        title_lbl.pack(side="top", fill="x")
        
        # Snippet
        if item['snippet']:
            snip_lbl = ctk.CTkLabel(info_frame, text=item['snippet'], font=ctk.CTkFont(size=12, slant="italic"), text_color="gray60", anchor="w")
            snip_lbl.pack(side="top", fill="x", pady=(2,0))
            
        # Dynamic Wrapping
        # Update wraplength on resize so text doesn't pushlayout wide
        def normalize_text_width(event):
            # 20 buffer for padding
            new_width = event.width - 20 
            if new_width > 50:
                title_lbl.configure(wraplength=new_width)
                if item['snippet']:
                    snip_lbl.configure(wraplength=new_width)
        
        info_frame.bind("<Configure>", normalize_text_width)

    def open_file(self, path):
        try:
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file: {e}")

if __name__ == "__main__":
    app = App()
    app.mainloop()
