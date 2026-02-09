import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import os
from parsers import get_parser

class FileEventHandler(FileSystemEventHandler):
    def __init__(self, db, callback=None):
        self.db = db
        self.callback = callback
        self.supported_extensions = {'.docx', '.doc', '.xlsx', '.pptx'}

    def process(self, event):
        if event.is_directory: return
        
        filename = os.path.basename(event.src_path)
        if filename.startswith('~$'): return
        
        ext = os.path.splitext(filename)[1].lower()
        if ext not in self.supported_extensions: return
        
        # We delay slightly to ensure file write is complete (very common issue with Office files)
        # But blocking here blocks the observer thread. Ideally we'd queue it.
        # For this simple app, we'll try a small sleep or just try/except.
        time.sleep(1.0)
        
        try:
            path = os.path.normpath(event.src_path)
            mtime = os.path.getmtime(path)
            parser = get_parser(ext)
            if parser:
                content = parser(path)
                self.db.insert_or_update_document(
                    path=path,
                    filename=filename,
                    extension=ext,
                    content=content,
                    last_modified=mtime
                )
                print(f"Watchdog: Updated index for {filename}")
                if self.callback: self.callback(filename)
        except Exception as e:
            print(f"Watchdog error processing {filename}: {e}")

    def on_modified(self, event):
        self.process(event)

    def on_created(self, event):
        self.process(event)
    
    # We could handle deletes too, but FileSystemEventHandler's on_deleted might be tricky 
    # if we only have the path. Our DB has remove_missing_files but that scans all.
    # Let's add a specific remove method to DB or just leave deletions for the full re-scan?
    # Real-time deletion handling is good.
    def on_deleted(self, event):
        if event.is_directory: return
        try:
            # We need to delete by PATH
            conn = self.db.get_connection()
            cursor = conn.cursor()
            path = os.path.normpath(event.src_path)
            cursor.execute('DELETE FROM documents WHERE path = ?', (path,))
            conn.commit()
            conn.close()
            print(f"Watchdog: Removed index for {path}")
        except Exception as e:
            print(f"Watchdog delete error: {e}")

class Watcher:
    def __init__(self, db, folder_list):
        self.db = db
        self.folder_list = folder_list
        self.observer = Observer()
        self.event_handler = FileEventHandler(db)
        
    def start(self):
        for folder in self.folder_list:
            if os.path.exists(folder):
                self.observer.schedule(self.event_handler, folder, recursive=True)
                print(f"Watcher started on {folder}")
            else:
                print(f"Watcher skipped invalid folder: {folder}")
        self.observer.start()
        
    def stop(self):
        self.observer.stop()
        self.observer.join()
