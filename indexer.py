import os
import threading
import time
from parsers import get_parser
from db import Database

class Indexer:
    def __init__(self, db: Database):
        self.db = db
        self.stop_event = threading.Event()
        self.is_running = False
        self.current_status = ""
        self.files_indexed = 0
        self.total_docs_found = 0

    def index_folders(self, folder_list, callback=None):
        """
        Walk through the list of directories, parse supported files, and add to DB.
        Runs in a separate thread.
        """
        self.stop_event.clear()
        self.is_running = True
        self.files_indexed = 0
        self.total_docs_found = 0
        
        thread = threading.Thread(target=self._index_worker, args=(folder_list, callback))
        thread.start()

    def stop(self):
        self.stop_event.set()

    def _index_worker(self, folder_list, callback):
        supported_extensions = {'.docx', '.doc', '.xlsx', '.pptx'}
        
        # First pass: Count files for progress bar across ALL folders
        self.current_status = "Scanning directories..."
        if callback: callback("scanning", 0)
        
        all_files = []
        for root_path in folder_list:
            if self.stop_event.is_set(): break
            if not os.path.exists(root_path): continue
            
            for root, dirs, files in os.walk(root_path):
                if self.stop_event.is_set(): break
                for file in files:
                    # SKIP TEMPORARY FILES
                    if file.startswith('~$'):
                        continue
                        
                    ext = os.path.splitext(file)[1].lower()
                    if ext in supported_extensions:
                        all_files.append(os.path.normpath(os.path.join(root, file)))
        
        self.total_docs_found = len(all_files)
        
        # Track active paths to clean up stale DB entries later
        active_paths = set(all_files)
        
        # Optimization: Fetch existing file timestamps to skip unchanged files
        existing_mtimes = self.db.get_path_mtime_map()
        
        # Second pass: Process files
        last_update_time = 0
        for idx, file_path in enumerate(all_files):
            if self.stop_event.is_set(): break
            
            filename = os.path.basename(file_path)
            ext = os.path.splitext(filename)[1].lower()
            
            # Throttle updates to avoid freezing UI (max 10 updates per second)
            current_time = time.time()
            if current_time - last_update_time > 0.1 or idx == self.total_docs_found - 1:
                self.current_status = f"Indexing: {filename}"
                if callback: callback("indexing", (idx / self.total_docs_found) * 100, f"Indexing... {int((idx/self.total_docs_found)*100)}%")
                last_update_time = current_time
            
            try:
                # Normalize path for consistency
                norm_path = os.path.normpath(file_path)
                
                # Check modified time
                mtime = os.path.getmtime(norm_path)
                
                # INCREMENTAL CHECK:
                # If file exists in DB and hasn't changed (using 1s epsilon for filesystem precision differences)
                if norm_path in existing_mtimes and abs(existing_mtimes[norm_path] - mtime) < 1.0:
                    # File is up to date
                    continue
                
                parser = get_parser(ext)
                if parser:
                    content = parser(norm_path)
                    self.db.insert_or_update_document(
                        path=norm_path,
                        filename=filename,
                        extension=ext,
                        content=content,
                        last_modified=mtime
                    )
                    self.files_indexed += 1
            except Exception as e:
                print(f"Failed to index {file_path}: {e}")

        # Cleanup: Remove files from DB that are no longer in ANY of the scanned directories
        if not self.stop_event.is_set():
            self.current_status = "Cleaning up index..."
            if callback: callback("indexing", 100, "Removing deleted files...")
            self.db.remove_missing_files(active_paths)

        self.is_running = False
        self.current_status = "Indexing complete."
        if callback: callback("complete", 100, f"Indexed {self.files_indexed} files.")
