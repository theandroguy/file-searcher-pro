import os
import docx
import openpyxl
from pptx import Presentation
import win32com.client
import pythoncom

def parse_docx(file_path):
    """Extract text from a .docx file."""
    try:
        doc = docx.Document(file_path)
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    full_text.append(cell.text)
        return '\n'.join(full_text)
    except Exception as e:
        print(f"Error parsing docx {file_path}: {e}")
        return ""

def parse_doc(file_path):
    """Extract text from a .doc file using COM (Windows only)."""
    try:
        pythoncom.CoInitialize()
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc = word.Documents.Open(file_path)
        text = doc.Content.Text
        doc.Close()
        # word.Quit() # Don't quit if we want to reuse? Better to quit to clean up.
        # process might linger if we don't quit, but quitting might kill other docs?
        # Usually safe to Quit application if we created it.
        # To be safe, let's NOT Quit application every file, that's slow.
        # But we create new Dispatch every time here... slow.
        # Optimization: Ideally pass word instance. For now, just Quit.
        word.Quit()
        return text
    except Exception as e:
        print(f"Error parsing doc {file_path}: {e}")
        return ""

def parse_xlsx(file_path):
    """Extract text from a .xlsx file."""
    try:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        full_text = []
        for sheet in wb:
            for row in sheet.iter_rows(values_only=True):
                # Filter out None values and convert to string
                row_text = [str(cell) for cell in row if cell is not None]
                if row_text:
                    full_text.append(" ".join(row_text))
        wb.close()
        return '\n'.join(full_text)
    except Exception as e:
        print(f"Error parsing xlsx {file_path}: {e}")
        return ""

def parse_pptx(file_path):
    """Extract text from a .pptx file."""
    try:
        prs = Presentation(file_path)
        full_text = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    full_text.append(shape.text)
        return '\n'.join(full_text)
    except Exception as e:
        print(f"Error parsing pptx {file_path}: {e}")
        return ""

def get_parser(extension):
    """Return the appropriate parser function based on extension."""
    ext = extension.lower()
    if ext == '.docx':
        return parse_docx
    elif ext == '.doc':
        return parse_doc
    elif ext == '.xlsx':
        return parse_xlsx
    elif ext == '.pptx':
        return parse_pptx
    return None
