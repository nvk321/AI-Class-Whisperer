"""Google Vision helper: render PDF pages to images and use the Vision API
to perform document_text_detection. Returns combined text and image metadata.

This module uses lazy imports and raises informative errors when the client or
credentials are missing. It expects the environment variable
`GOOGLE_APPLICATION_CREDENTIALS` to be set to a service account JSON file
path that has Vision API enabled.
"""
import os
from typing import List, Optional, Tuple


def extract_text_from_pdf_with_google(file_path: str, dest_dir: Optional[str] = None) -> Tuple[str, List[dict]]:
    """Use Google Vision's document_text_detection on each page image.

    Returns (full_text, images_meta) where images_meta is a list of dicts with
    'path' and 'page'.
    """
    try:
        from google.cloud import vision
    except Exception as e:
        raise ImportError(
            "google-cloud-vision is required for Google Vision OCR. Install with `pip install google-cloud-vision`."
        ) from e

    # Ensure credentials are present
    if not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        raise RuntimeError(
            "Environment variable GOOGLE_APPLICATION_CREDENTIALS is not set. "
            "Create a service account JSON and set this variable as described in the README."
        )

    # Render pages to images using PyMuPDF renderer already present in the repo
    try:
        from .pdf_utils import pdf_to_images_pymupdf
    except Exception:
        raise RuntimeError("PyMuPDF fallback renderer not available. Install `pymupdf`.")

    images = pdf_to_images_pymupdf(file_path, dest_dir=dest_dir)

    client = vision.ImageAnnotatorClient()
    full_text = []
    images_meta = []

    for i, img_path in enumerate(images):
        with open(img_path, "rb") as f:
            content = f.read()
        image = vision.Image(content=content)
        # document_text_detection gives the most complete extracted text
        resp = client.document_text_detection(image=image)
        if resp.error.message:
            # continue but include a warning
            print(f"Google Vision error on page {i+1}: {resp.error.message}")
        page_text = ""
        if resp.full_text_annotation and resp.full_text_annotation.text:
            page_text = resp.full_text_annotation.text
        else:
            # fallback to text_annotations
            if resp.text_annotations and len(resp.text_annotations) > 0:
                page_text = resp.text_annotations[0].description

        full_text.append(page_text)
        images_meta.append({"path": os.path.basename(img_path), "page": i + 1})

    return "\n\n".join(full_text), images_meta
