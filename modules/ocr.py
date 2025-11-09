import os
import json
# PIL Image; heavy optional libs (easyocr/pytesseract) are lazy-loaded inside functions
from PIL import Image
# Do not import heavy optional libs at module import time; lazy-load them inside functions
_have_easyocr = False

from .pdf_utils import extract_text_from_pdf, extract_embedded_images


def ocr_image(path):
    text = ""
    try:
        # First try EasyOCR if available (better for handwriting) - lazy import
        global _have_easyocr
        if not _have_easyocr:
            try:
                import easyocr
                _have_easyocr = True
                reader = easyocr.Reader(["en"], gpu=False)
            except Exception:
                _have_easyocr = False
                reader = None
        else:
            # if previously loaded, get reader via import
            try:
                import easyocr
                reader = easyocr.Reader(["en"], gpu=False)
            except Exception:
                reader = None
        if reader is not None:
            res = reader.readtext(path, detail=0)
            text = "\n".join(res)
        # Fallback/add pytesseract (lazy import)
        try:
            import pytesseract
            t = pytesseract.image_to_string(Image.open(path))
        except Exception:
            t = ""
        if t and t.strip():
            if text:
                text = text + "\n" + t
            else:
                text = t
    except Exception as e:
        print("OCR error:", e)
    return text


def extract_text_and_images(file_path, dest_dir, force_ocr: bool = False):
    """Given a PDF or image file, produce extracted text and a list of stored image paths.
    Returns (text, [image_meta]) where image_meta is dicts with path and page index.
    """
    os.makedirs(dest_dir, exist_ok=True)
    images_meta = []
    extracted_text = []
    ext = os.path.splitext(file_path)[1].lower()
    if ext in [".pdf"]:
        if force_ocr:
            # Force rasterize pages and OCR each page
            try:
                from .pdf_utils import pdf_to_images, pdf_to_images_pymupdf
            except Exception:
                pdf_to_images = None
                pdf_to_images_pymupdf = None

            pages = None
            # try Poppler/pdf2image first
            if pdf_to_images is not None:
                try:
                    pages = pdf_to_images(file_path, dest_dir)
                except Exception:
                    pages = None
            # fallback to PyMuPDF
            if pages is None and pdf_to_images_pymupdf is not None:
                try:
                    pages = pdf_to_images_pymupdf(file_path, dest_dir)
                except Exception:
                    pages = None

            if not pages:
                raise RuntimeError("Unable to render PDF pages for OCR. Install Poppler or PyMuPDF.")

            for i, p in enumerate(pages):
                text = ocr_image(p)
                extracted_text.append(text)
                images_meta.append({"path": os.path.basename(p), "page": i + 1})
        else:
            # Prefer direct text extraction from the PDF (no page rasterization).
            # This uses PyPDF's text extraction and only falls back to OCR when
            # necessary inside extract_text_from_pdf.
            text = extract_text_from_pdf(file_path)
            extracted_text.append(text)
    else:
        # treat as image
        dest = os.path.join(dest_dir, os.path.basename(file_path))
        if file_path != dest:
            try:
                Image.open(file_path).save(dest)
            except Exception:
                pass
        text = ocr_image(dest)
        extracted_text.append(text)
        images_meta.append({"path": os.path.basename(dest), "page": 1})

    return "\n\n".join(extracted_text), images_meta
