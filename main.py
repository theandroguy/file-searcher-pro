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

APP_DATA_DIR = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), "DocSearcher")
if not os.path.exists(APP_DATA_DIR):
    os.makedirs(APP_DATA_DIR)
CONFIG_FILE = os.path.join(APP_DATA_DIR, "config.json")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("File Searcher Pro")
        self.geometry("1200x800")
        
        # Configure grid layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Initialize backend
        self.db = Database()
        self.config = self.load_config()
        self.indexer = Indexer(self.db)
        self.search_engine = SearchEngine(self.db)
        
        # Watcher Config
        self.watcher = None 
        sources = self.config.get("sources", [])
        if sources:
             self.start_watcher(sources)

        # Variables
        self.search_timer = None
        self.exact_match_var = ctk.BooleanVar(value=False)
        self.hindi_mode_var = ctk.BooleanVar(value=False)
        self.sort_var = ctk.StringVar(value="Relevance")

        # --- Sidebar (Left Panel) ---
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(10, weight=1)

        # Title
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="DOC SEARCHER", font=ctk.CTkFont(family="Roboto", size=24, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(40, 20), sticky="w")
        
        # Stats
        self.stats_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="#2B2B2B", corner_radius=10)
        self.stats_frame.grid(row=1, column=0, padx=15, pady=10, sticky="ew")
        
        self.doc_count_var = ctk.StringVar(value="0")
        ctk.CTkLabel(self.stats_frame, text="INDEXED DOCS", font=ctk.CTkFont(size=10, weight="bold"), text_color="gray").pack(side="top", pady=(10,0), padx=10, anchor="w")
        ctk.CTkLabel(self.stats_frame, textvariable=self.doc_count_var, font=ctk.CTkFont(size=32, weight="bold"), text_color="#3B8ED0").pack(side="top", pady=(0,10), padx=10, anchor="w")
        self.refresh_stats()

        # Sources Section
        ctk.CTkLabel(self.sidebar_frame, text="SOURCES", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray").grid(row=2, column=0, padx=20, pady=(20, 5), sticky="w")
        self.manage_sources_btn = ctk.CTkButton(self.sidebar_frame, text="📂 Manage Sources", height=32, font=ctk.CTkFont(size=13), command=self.open_sources_dialog)
        self.manage_sources_btn.grid(row=3, column=0, padx=15, pady=5, sticky="ew")

        # Filters Section
        ctk.CTkLabel(self.sidebar_frame, text="FILE TYPES", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray").grid(row=4, column=0, padx=20, pady=(20, 5), sticky="w")
        
        filters = self.config.get("filters", {})
        self.var_docx = ctk.BooleanVar(value=filters.get("docx", True))
        self.var_xlsx = ctk.BooleanVar(value=filters.get("xlsx", True))
        self.var_pptx = ctk.BooleanVar(value=filters.get("pptx", True))
        self.var_doc = ctk.BooleanVar(value=filters.get("doc", True))

        self.create_filter_chk(self.sidebar_frame, "Word (.docx)", self.var_docx, 5)
        self.create_filter_chk(self.sidebar_frame, "Word 97 (.doc)", self.var_doc, 6)
        self.create_filter_chk(self.sidebar_frame, "Excel (.xlsx)", self.var_xlsx, 7)
        self.create_filter_chk(self.sidebar_frame, "PowerPoint (.pptx)", self.var_pptx, 8)

        # Search Options
        ctk.CTkLabel(self.sidebar_frame, text="OPTIONS", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray").grid(row=9, column=0, padx=20, pady=(20, 5), sticky="w")
        ctk.CTkSwitch(self.sidebar_frame, text="Exact Match", variable=self.exact_match_var, font=ctk.CTkFont(size=13)).grid(row=10, column=0, padx=20, pady=5, sticky="w")
        
        # Tools
        self.reindex_btn = ctk.CTkButton(self.sidebar_frame, text="🔄 Refresh All", height=32, fg_color="transparent", border_width=1, border_color="gray50", text_color=("gray10", "gray90"), command=self.start_indexing)
        self.reindex_btn.grid(row=11, column=0, padx=15, pady=20, sticky="ew")

        # --- Main Area (Right Panel) ---
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_frame.grid_rowconfigure(3, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)

        # Header Frame
        self.header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", pady=(10, 10))
        self.header_frame.grid_columnconfigure(0, weight=1)

        self.welcome_label = ctk.CTkLabel(self.header_frame, text="What are you looking for?", font=ctk.CTkFont(size=28, weight="bold"))
        self.welcome_label.grid(row=0, column=0, sticky="w")
        
        # Status Bar
        self.status_frame = ctk.CTkFrame(self.header_frame, height=30, fg_color=("gray90", "gray25"), corner_radius=15)
        self.status_frame.grid(row=0, column=1, sticky="e")
        self.status_frame.grid_remove() # Hidden by default
        
        self.status_label = ctk.CTkLabel(self.status_frame, text="", font=ctk.CTkFont(size=12), text_color="gray")
        self.status_label.pack(side="left", padx=(15, 10), pady=2)
        
        self.status_progress = ctk.CTkProgressBar(self.status_frame, width=100, height=8, progress_color="#2b5797")
        self.status_progress.pack(side="right", padx=(0, 15), pady=2)

        # Search Control Row
        self.search_ctrl_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.search_ctrl_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
        self.search_ctrl_frame.grid_columnconfigure(0, weight=1)

        # Search Bar
        self.search_entry = ctk.CTkEntry(self.search_ctrl_frame, placeholder_text="Type to search...", height=50, font=ctk.CTkFont(size=16), border_width=0, corner_radius=15, fg_color=("gray85", "gray20"))
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.search_entry.bind("<Return>", lambda e: self.perform_search())
        self.search_entry.bind("<KeyRelease>", self.on_key_release)
        
        # Right Controls (Hindi, Sort)
        self.ctrl_right = ctk.CTkFrame(self.search_ctrl_frame, fg_color="transparent")
        self.ctrl_right.grid(row=0, column=1, sticky="e")
        
        # Hindi Toggle
        self.hindi_switch = ctk.CTkSwitch(self.ctrl_right, text="Hindi Input", variable=self.hindi_mode_var, command=self.on_hindi_toggle, font=ctk.CTkFont(size=12))
        self.hindi_switch.pack(side="left", padx=10)
        
        # Sort Dropdown
        ctk.CTkLabel(self.ctrl_right, text="Sort by:", font=ctk.CTkFont(size=12)).pack(side="left", padx=(5,5))
        self.sort_menu = ctk.CTkOptionMenu(self.ctrl_right, values=["Relevance", "Newest", "Oldest", "Name"], variable=self.sort_var, command=lambda x: self.perform_search(), width=110)
        self.sort_menu.pack(side="left")

        # Results List
        self.results_area = ctk.CTkScrollableFrame(self.main_frame, label_text="", fg_color="transparent")
        self.results_area.grid(row=3, column=0, sticky="nsew")
        self.results_area.grid_columnconfigure(0, weight=1)
        
        # Auto-index check
        if sources and self.db.get_document_count() == 0:
             self.after(1000, lambda: self.start_indexing())

    def create_filter_chk(self, parent, text, var, row):
        chk = ctk.CTkCheckBox(parent, text=text, variable=var, command=self.save_config, font=ctk.CTkFont(size=13), corner_radius=20)
        chk.grid(row=row, column=0, padx=20, pady=8, sticky="w")

    def load_config(self):
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def save_config(self):
        config = {
            "sources": self.config.get("sources", []),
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

    def open_sources_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Manage Sources")
        dialog.geometry("500x400")
        dialog.transient(self) # Keep on top
        
        # List
        list_frame = ctk.CTkScrollableFrame(dialog)
        list_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        sources = self.config.get("sources", [])
        
        def refresh_list():
            for w in list_frame.winfo_children(): w.destroy()
            for path in sources:
                f = ctk.CTkFrame(list_frame, fg_color=("gray90", "gray25"))
                f.pack(fill="x", pady=2)
                ctk.CTkLabel(f, text=path, anchor="w").pack(side="left", padx=10, fill="x", expand=True)
                ctk.CTkButton(f, text="❌", width=30, fg_color="transparent", text_color="red", hover_color=("gray80", "gray30"), 
                              command=lambda p=path: remove_source(p)).pack(side="right", padx=5)

        def add_source():
            path = filedialog.askdirectory()
            if path and path not in sources:
                sources.append(path)
                self.config["sources"] = sources
                self.save_config()
                refresh_list()
                self.start_watcher(sources) # Restart watcher
                if messagebox.askyesno("Index Now?", f"Do you want to index {os.path.basename(path)} now?"):
                    self.start_indexing()

        def remove_source(path):
            if path in sources:
                sources.remove(path)
                self.config["sources"] = sources
                self.save_config()
                refresh_list()
                self.start_watcher(sources) # Restart watcher

        refresh_list()
        
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=20)
        ctk.CTkButton(btn_frame, text="Add Folder", command=add_source).pack(side="right")

    def start_watcher(self, folder_list):
        if self.watcher:
            self.watcher.stop()
        try:
            self.watcher = Watcher(self.db, folder_list)
            self.watcher.start()
        except Exception as e:
            print(f"Could not start watcher: {e}")

    def start_indexing(self):
        sources = self.config.get("sources", [])
        if not sources:
            messagebox.showwarning("No Sources", "Please add source folders securely.")
            self.open_sources_dialog()
            return

        self.status_frame.grid()
        self.status_label.configure(text="Starting Index...")
        self.status_progress.set(0)
        
        # Run callback
        self.indexer.index_folders(sources, callback=self.update_indexing_status)

    def update_indexing_status(self, state, progress, message=""):
        self.after(0, lambda: self._safe_update_status(state, progress, message))

    def _safe_update_status(self, state, progress, message):
        if state == "indexing":
            self.status_label.configure(text=message)
            self.status_progress.set(progress / 100)
        elif state == "complete":
            self.status_label.configure(text="Done!")
            self.status_progress.set(1)
            self.refresh_stats()
            self.after(3000, self.status_frame.grid_remove)

    def refresh_stats(self):
        count = self.db.get_document_count()
        self.doc_count_var.set(f"{count:,}")

    def on_key_release(self, event):
        # Debounce
        if self.search_timer:
            self.after_cancel(self.search_timer)
        self.search_timer = self.after(400, self.perform_search)
        
        # Transliteration placeholder (real-time is hard without library/API)
        # If Hindi mode is on, we simply treat input as English chars mapping to Hindi or direct input?
        # User said "text becomes english" so they type 'namaste' -> 'नमस्ते'
        # Proper transliteration is complex.
        # We will do transliteration just before Search if needed, or update Entry?
        # Use on_key_release to update entry is tricky because of cursor position.
        # Let's perform transliteration during SEARCH execution for now, 
        # or show a "Suggested: नमस्ते" label?
        if self.hindi_mode_var.get() and self.search_entry.get():
             # Basic check
             pass

    def on_hindi_toggle(self):
        if self.hindi_mode_var.get():
            self.search_entry.configure(placeholder_text="Type (e.g. 'namaste' -> 'नमस्ते')...")
        else:
            self.search_entry.configure(placeholder_text="Type to search...")

    def perform_search(self):
        query = self.search_entry.get()
        if not query: 
            self.clear_results()
            return

        # Handle Transliteration
        if self.hindi_mode_var.get():
            # Simple phonetic mapping (very basic demo)
            # In a real app, use 'google-transliteration-api' via requests (if allowed)
            # or 'indic-transliteration' package.
            # Here I'll implement a VERY basic mapper for common chars just to show functionality.
            query = self.transliterate_hindi(query)
            
        self.welcome_label.configure(text=f"Results for '{query}'")
        
        filters = []
        if self.var_docx.get(): filters.append('.docx')
        if self.var_doc.get(): filters.append('.doc')
        if self.var_xlsx.get(): filters.append('.xlsx')
        if self.var_pptx.get(): filters.append('.pptx')
        
        self.clear_results()
            
        # Run search
        sort_mode = self.sort_var.get().lower()
        exact = self.exact_match_var.get()
        
        results = self.search_engine.search(query, filters=filters, exact_match=exact, sort_by=sort_mode)
        
        if not results:
            ctk.CTkLabel(self.results_area, text="No matches found.", font=ctk.CTkFont(size=16)).pack(pady=40)
            return
            
        for item in results:
            self.create_result_card(item)

    def transliterate_hindi(self, text):
        # Simple mapping for demo
        # A full engine is too big for this file.
        # If user wants robust Hindi, we should install 'indic_transliteration'.
        # For now, minimal phonetic replacement.
        mapping = {
            'namaste': 'नमस्ते', 'hindi': 'हिंदी', 'document': 'दस्तावेज़', 'file': 'फ़ाइल',
            'ka': 'क', 'kha': 'ख', 'ga': 'ग', 'gha': 'घ',
            'a': 'अ', 'aa': 'आ', 'i': 'इ', 'ii': 'ई', 'u': 'उ', 'uu': 'ऊ'
        }
        # Only replace full words if in mapping, else return text
        # This is primitive.
        return mapping.get(text.lower(), text) 

    def clear_results(self):
        for widget in self.results_area.winfo_children():
            widget.destroy()

    def create_result_card(self, item):
        card = ctk.CTkFrame(self.results_area, fg_color=("gray95", "gray20"), corner_radius=10)
        card.pack(fill="x", padx=5, pady=6)
        
        # Color strip
        color_map = {'.docx': "#2b5797", '.doc': "#2b5797", '.xlsx': "#217346", '.pptx': "#b7472a"}
        type_color = color_map.get(item['type'], "gray")
        ctk.CTkFrame(card, width=5, height=60, fg_color=type_color, corner_radius=5).pack(side="left", fill="y", padx=(0,10))
        
        # Open
        ctk.CTkButton(card, text="OPEN", width=60, height=24, fg_color="transparent", border_width=1, border_color="gray60", text_color=("gray10", "gray90"), 
                     command=lambda p=item['path']: self.open_file(p)).pack(side="right", padx=5)

        # Score/Date
        # Show Date?
        import datetime
        date_str = ""
        if 'last_modified' in item:
             dt = datetime.datetime.fromtimestamp(item['last_modified'])
             date_str = dt.strftime("%Y-%m-%d")

        meta_frame = ctk.CTkFrame(card, fg_color="transparent")
        meta_frame.pack(side="right", padx=10)
        
        score_val = int(item['score'])
        score_color = "#2e7d32" if score_val > 90 else "#f57f17" if score_val > 60 else "#c62828"
        
        ctk.CTkLabel(meta_frame, text=f"{score_val}% Match", font=ctk.CTkFont(size=11, weight="bold"), text_color=score_color).pack(anchor="e")
        ctk.CTkLabel(meta_frame, text=date_str, font=ctk.CTkFont(size=10), text_color="gray60").pack(anchor="e")

        # Info
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True, padx=5, pady=8)
        
        title_lbl = ctk.CTkLabel(info_frame, text=item['filename'], font=ctk.CTkFont(size=15, weight="bold"), anchor="w")
        title_lbl.pack(side="top", fill="x")
        
        if item['snippet']:
            snip_lbl = ctk.CTkLabel(info_frame, text=item['snippet'], font=ctk.CTkFont(size=12, slant="italic"), text_color="gray60", anchor="w")
            snip_lbl.pack(side="top", fill="x", pady=(2,0))
            
        # Wrapping
        def normalize_text_width(event):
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
