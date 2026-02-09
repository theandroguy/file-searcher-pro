import sqlite3
import os

DB_NAME = "file_searcher.db"

class Database:
    def __init__(self, db_path=None):
        if db_path is None:
            # Store in Local AppData for the current user
            app_data = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), "DocSearcher")
            if not os.path.exists(app_data):
                os.makedirs(app_data)
            self.db_path = os.path.join(app_data, DB_NAME)
        else:
            self.db_path = db_path
        
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        """Initialize the database schema."""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                extension TEXT NOT NULL,
                content TEXT,
                last_modified REAL
            )
        ''')
        
        # Create an index on filename for faster lookups (though fuzzy search might scan all)
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_filename ON documents(filename)')
        
        conn.commit()
        conn.close()

    def insert_or_update_document(self, path, filename, extension, content, last_modified):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO documents (path, filename, extension, content, last_modified)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    content=excluded.content,
                    last_modified=excluded.last_modified,
                    filename=excluded.filename,
                    extension=excluded.extension
            ''', (path, filename, extension, content, last_modified))
            conn.commit()
        except Exception as e:
            print(f"Error inserting document {filename}: {e}")
        finally:
            conn.close()

    def get_all_documents_metadata(self):
        """Retrieve all docs but skip huge content to save memory during initial fuzzy scan if needed."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, path, filename, extension FROM documents')
        results = cursor.fetchall()
        conn.close()
        return results

    def get_all_documents(self):
        """Get everything including content and last_modified."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, path, filename, extension, content, last_modified FROM documents')
        results = cursor.fetchall()
        conn.close()
        return results

    def clear_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM documents')
        conn.commit()
        conn.close()
    
    def get_document_count(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM documents')
        count = cursor.fetchone()[0]
        conn.close()
        return count

    def remove_missing_files(self, active_paths):
        """Remove documents from DB that are not in the active_paths set."""
        # This is a bit heavy for huge DBs, but for 10k it's fine.
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Get all paths currently in DB
        cursor.execute('SELECT id, path FROM documents')
        db_paths = cursor.fetchall()
        
        ids_to_delete = []
        for doc_id, path in db_paths:
            if path not in active_paths:
                ids_to_delete.append(doc_id)
        
        if ids_to_delete:
            # Batch delete
            cursor.executemany('DELETE FROM documents WHERE id = ?', [(i,) for i in ids_to_delete])
            conn.commit()
            print(f"Removed {len(ids_to_delete)} stale documents.")
            
        conn.close()

    def get_path_mtime_map(self):
        """Return a dictionary {path: last_modified} for all documents."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT path, last_modified FROM documents')
        results = cursor.fetchall()
        conn.close()
        return {row[0]: row[1] for row in results}
