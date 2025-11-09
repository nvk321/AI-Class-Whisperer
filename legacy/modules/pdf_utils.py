import os
from typing import List, Optional
from PIL import Image
# pypdf (PdfReader) is imported lazily inside extract_text_from_pdf to avoid
# requiring it at module import time when only image-based functions are used.

# Optional: pytesseract for OCR fallback
try:
    import pytesseract
    OCR_LIBS_AVAILABLE = True
except Exception:
    OCR_LIBS_AVAILABLE = False


def pdf_to_images(pdf_path: str, dest_dir: Optional[str] = None, dpi: int = 200, poppler_path: Optional[str] = None) -> List[str]:
    """Convert a PDF into PNG images, one per page.

    If Poppler is not on PATH, set the `POPPLER_PATH` environment variable to the
    Poppler `bin` directory (or pass it via `poppler_path`) so pdf2image can find
    the `pdfinfo` binary on Windows.
    """
    if dest_dir:
        os.makedirs(dest_dir, exist_ok=True)

    if poppler_path is None:
        poppler_path = os.environ.get("POPPLER_PATH")

    # Import pdf2image lazily because it's an optional dependency and may not be
    # installed in some environments. If it's missing, raise an informative error
    # so callers can decide what to do (fall back to PyMuPDF or ask user to install).
    try:
        from pdf2image import convert_from_path
    except Exception as e:
        raise ImportError(
            "pdf2image is required for PDF->image conversion. Install with `pip install pdf2image` "
            "and ensure Poppler is available (set POPPLER_PATH or add to PATH)."
        ) from e

    convert_kwargs = {"dpi": dpi}
    if poppler_path:
        convert_kwargs["poppler_path"] = poppler_path

    images = convert_from_path(pdf_path, **convert_kwargs)
    out_paths: List[str] = []
    for i, img in enumerate(images):
        fname = os.path.splitext(os.path.basename(pdf_path))[0]
        out_name = f"{fname}_page_{i+1}.png"
        out_path = os.path.join(dest_dir, out_name) if dest_dir else out_name
        img.save(out_path, "PNG")
        out_paths.append(out_path)
    return out_paths


def pdf_to_images_pymupdf(pdf_path: str, dest_dir: Optional[str] = None, dpi: int = 200) -> List[str]:
    """Render PDF pages to PNG images using PyMuPDF (fitz) as a fallback when
    Poppler/pdf2image is not available. Returns list of image file paths.
    """
    try:
        import fitz  # PyMuPDF
        from PIL import Image as PILImage
    except Exception as e:
        raise ImportError("PyMuPDF (fitz) is required for PDF->image fallback. Install with `pip install pymupdf`") from e

    if dest_dir:
        os.makedirs(dest_dir, exist_ok=True)

    doc = fitz.open(pdf_path)
    out_paths: List[str] = []
    zoom = dpi / 72  # 72 dpi is the default resolution
    mat = fitz.Matrix(zoom, zoom)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_data = pix.tobytes("png")
        fname = os.path.splitext(os.path.basename(pdf_path))[0]
        out_name = f"{fname}_page_{i+1}.png"
        out_path = os.path.join(dest_dir, out_name) if dest_dir else out_name
        # write bytes to file
        with open(out_path, "wb") as f:
            f.write(img_data)
        out_paths.append(out_path)
    return out_paths


def extract_embedded_images(pdf_path: str, dest_dir: Optional[str] = None) -> List[str]:
    """Delegates to pdf_to_images for now. Placeholder for more advanced extraction."""
    return pdf_to_images(pdf_path, dest_dir)


def extract_text_from_pdf(file_path: str, poppler_path: Optional[str] = None) -> str:
    """Extract text from a PDF using PyPDF first; fall back to OCR if needed.

    When OCR is used pdf2image will also need Poppler. The function will pass
    `poppler_path` through to the converter or read the `POPPLER_PATH` env var.
    """
    text = ""

    # --- 1. Try PyPDF extraction first ---
    try:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        for page in reader.pages:
            text += page.extract_text() or ""
        if text.strip():
            return clean_text(text)
    except Exception as e:
        # pypdf might not be installed or extraction failed
        print(f"PyPDF failed: {e}")

    # --- 2. OCR fallback if available ---
    # If the extracted text is empty or very short, try OCR. Prefer pdf2image
    # + Poppler, but if that's not available use PyMuPDF as a fallback renderer.
    short_text_threshold = 80
    if OCR_LIBS_AVAILABLE or True:
        try:
            need_ocr = not text.strip() or len(clean_text(text)) < short_text_threshold
        except Exception:
            need_ocr = True

        if need_ocr:
            # try pdf2image/poppler first
            images = None
            try:
                images = pdf_to_images(file_path, dest_dir=None, dpi=200, poppler_path=poppler_path)
            except Exception:
                # fallback to PyMuPDF renderer
                try:
                    images = pdf_to_images_pymupdf(file_path, dest_dir=None, dpi=200)
                except Exception as e:
                    print(f"⚠️ No renderer available for OCR: {e}")
                    return clean_text(text)

            try:
                for img in images:
                    if isinstance(img, str):
                        from PIL import Image as PILImage

                        im = PILImage.open(img)
                    else:
                        im = img
                    # prefer easyocr if installed; ocr caller will handle fallbacks
                    try:
                        import pytesseract
                        text += pytesseract.image_to_string(im)
                    except Exception:
                        # if pytesseract isn't available, skip
                        pass
                return clean_text(text)
            except Exception as e:
                print(f"⚠️ OCR failed: {e}")
                return clean_text(text)
        else:
            return clean_text(text)
    else:
        print("⚠️ OCR skipped — Tesseract/pdf2image not available.")
        return ""


def clean_text(text: str) -> str:
    """Simple cleanup: remove extra spaces and blank lines."""
    lines = text.splitlines()
    cleaned = " ".join(line.strip() for line in lines if line.strip())
    return cleaned
