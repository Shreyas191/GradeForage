"""
Utility functions shared across grading strategies.
"""
from django.conf import settings


def compute_letter_grade(score: float) -> str:
    """
    Convert a numeric score (0-100) to a letter grade using the
    configured grading scale thresholds.

    Grading Scale:
      >= 90% → A
      >= 75% → B
      >= 60% → C
      <  60% → D
    """
    config = settings.GRADING
    if score >= config['GRADE_A_THRESHOLD']:
        return 'A'
    elif score >= config['GRADE_B_THRESHOLD']:
        return 'B'
    elif score >= config['GRADE_C_THRESHOLD']:
        return 'C'
    else:
        return 'D'


def extract_text_from_file(file_path: str) -> str:
    """
    Extract plain text content from a file based on its extension.
    Supports .txt (direct read) and .pdf (via PyPDF2).
    """
    if file_path.endswith('.pdf'):
        return _extract_pdf_text(file_path)
    else:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()


def _extract_pdf_text(file_path: str) -> str:
    """Extract text from a PDF file using PyPDF2."""
    from PyPDF2 import PdfReader
    reader = PdfReader(file_path)
    text_parts = []
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text_parts.append(page_text)
    return '\n'.join(text_parts)
