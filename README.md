# File Searcher Pro 🚀

File Searcher Pro is a high-performance desktop application designed to index and search through massive collections of documents (100,000+) in seconds. 

Whether you have years of archives or a sprawling library of corporate documents, File Searcher Pro makes finding that one specific phrase or filename effortless through intelligent indexing and fuzzy search.

## 🌟 Why File Searcher Pro?

Searching through 100,000+ documents using standard OS search can be painfully slow and often misses content within files. File Searcher Pro was developed specifically to solve this problem by:
- **Pre-indexing** document content into a lightweight SQLite database.
- **Providing instant results** as you type.
- **Supporting Fuzzy Match** to find documents even with typos or partial phrases.

## ✨ Features

- **Multi-Format Support**: Search within `.docx`, `.doc`, `.xlsx`, and `.pptx` files.
- **Multiple Sources**: Index and search across multiple folders simultaneously.
- **Fuzzy & Exact Search**: Toggle between fuzzy matching for typos or exact substring search for precision.
- **Hindi Support**: Built-in support for Hindi text search with transliteration (e.g., type "namaste" -> searches "नमस्ते").
- **Sorting Options**: Sort results by Relevance, Name, Date Newest, or Date Oldest.
- **Real-time Monitoring**: Automatically detects new, modified, or deleted files using background watchers.
- **Beautiful UI**: Modern, dark-themed interface built with `CustomTkinter`.
- **Fast Indexing**: Efficiently processes thousands of files with progress tracking.
- **One-Click Open**: Launch documents directly from the search results.

## 🛠️ Installation

### From Source
1. Clone the repository:
   ```bash
   git clone https://github.com/theandroguy/file-searcher-pro.git
   cd file-searcher-pro
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python main.py
   ```

## 🏗️ Building the Executable

To create a standalone Windows executable:
1. Ensure You have PyInstaller installed: `pip install pyinstaller`
2. Run the provided build script:
   ```bash
   ./build.bat
   ```
   Or use the manual command:
   ```bash
   pyinstaller --noconfirm --onedir --windowed --add-data "config.json;." main.py
   ```

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgements

- Built with [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)
- Powered by [RapidFuzz](https://github.com/maxbachmann/RapidFuzz) for blazing fast fuzzy matching.
