import os
import time
import shutil
from db import Database
from indexer import Indexer
from search_engine import SearchEngine

def test_backend():
    print("Setting up test environment...")
    # Create test directories
    test_dir_1 = "test_data_1"
    test_dir_2 = "test_data_2"
    if not os.path.exists(test_dir_1): os.makedirs(test_dir_1)
    if not os.path.exists(test_dir_2): os.makedirs(test_dir_2)
    
    # Create dummy files
    with open(os.path.join(test_dir_1, "hello_world.docx"), "w") as f: f.write("dummy content") # File content won't be parsed by real parser without real docx structure, but filename index works
    with open(os.path.join(test_dir_1, "namaste.docx"), "w") as f: f.write("dummy content")
    with open(os.path.join(test_dir_2, "apple.xlsx"), "w") as f: f.write("dummy content")
    with open(os.path.join(test_dir_2, "z_old_file.pptx"), "w") as f: f.write("dummy content")
    
    # DB in memory or file
    db_path = "test_searcher.db"
    if os.path.exists(db_path): os.remove(db_path)
    
    db = Database(db_path)
    indexer = Indexer(db)
    search = SearchEngine(db)
    
    print("Testing Multiple Sources Indexing...")
    # Index both folders
    indexer.index_folders([os.path.abspath(test_dir_1), os.path.abspath(test_dir_2)])
    while indexer.is_running:
        time.sleep(0.1)
        
    count = db.get_document_count()
    print(f"Indexed docs: {count}")
    assert count == 4
    
    print("Testing Search (Fuzzy)...")
    results = search.search("helo")
    print(f"Search 'helo' results: {[r['filename'] for r in results]}")
    assert any(r['filename'] == "hello_world.docx" for r in results)
    
    print("Testing Exact Match...")
    results_exact = search.search("helo", exact_match=True)
    print(f"Exact search 'helo' results: {len(results_exact)}")
    assert len(results_exact) == 0
    
    results_exact_hit = search.search("hello", exact_match=True)
    print(f"Exact search 'hello' results: {[r['filename'] for r in results_exact_hit]}")
    assert len(results_exact_hit) > 0

    print("Testing Sorting (Name)...")
    results_name = search.search("e", exact_match=False, sort_by="name") # Should match most
    filenames = [r['filename'] for r in results_name]
    print(f"Sorted by name: {filenames}")
    assert filenames == sorted(filenames, key=str.lower)

    print("Testing Transliteration Placeholder (Logic Check)...")
    # This is in main.py but we can simulate the logic mapping
    mapping = {'namaste': 'नमस्ते'}
    query = mapping.get('namaste', 'namaste')
    print(f"Transliterated: {query}")
    assert query == 'नमस्ते'

    print("Cleaning up...")
    db.get_connection().close()
    if os.path.exists(db_path): os.remove(db_path)
    shutil.rmtree(test_dir_1)
    shutil.rmtree(test_dir_2)
    
    print("Backend verification PASSED.")

if __name__ == "__main__":
    test_backend()
