"""PDF text extraction for the admin upload."""
import threading

import pypdfium2 as pdfium

_lock = threading.Lock()   # PDFium is not thread-safe
MAX_PAGES = 200


def reflow(text):
    """Join lines that were only broken because they reached the right edge of the PDF page."""
    rows = [r.strip() for r in text.replace('\r\n', '\n').replace('\r', '\n').split('\n')]
    width = max((len(r) for r in rows), default=0)
    out = ''
    for r in rows:
        out += r
        wrapped = width >= 20 and len(r) >= width * .85 and not r.endswith(('。', '．', '.', '：', ':', '」', '）'))
        if not wrapped:
            out += '\n'
        elif r[-1:].isascii():
            out += ' '
    return out.strip()


def extract(path):
    """Text of the PDF, pages separated by a blank line. Empty for scanned PDFs; ValueError if unreadable."""
    with _lock:
        try:
            doc = pdfium.PdfDocument(path)
        except pdfium.PdfiumError as err:
            raise ValueError('unreadable pdf') from err
        try:
            pages = []
            for n in range(min(len(doc), MAX_PAGES)):
                tp = doc[n].get_textpage()
                pages.append(reflow(tp.get_text_bounded().replace('\x00', '').replace('\ufffe', '')))
        finally:
            doc.close()
    return '\n\n'.join(p for p in pages if p)
