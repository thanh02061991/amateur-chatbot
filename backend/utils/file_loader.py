import os
from typing import Optional
import PyPDF2


class FileLoader:
    """
    FileLoader is responsible for loading text from .txt and .pdf files.
    """
    def __init__(self, encoding: str = 'utf-8'):
        self.encoding = encoding

    def load(self, file_path: str) -> str:
        """
        Load a file and return its text content.
        
        :param file_path: Path to the file (.txt or .pdf).
        :return: Extracted text.
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.pdf':
            return self._load_pdf(file_path)
        elif ext == '.txt':
            return self._load_txt(file_path)
        else:
            raise ValueError(f"Unsupported file extension: {ext}")

    def _load_txt(self, file_path: str) -> str:
        """
        Read a text file and return its contents.
        """
        with open(file_path, 'r', encoding=self.encoding) as f:
            return f.read()

    def _load_pdf(self, file_path: str) -> str:
        """
        Extract text from a PDF file.
        """
        text = []
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
        return '\n'.join(text)
