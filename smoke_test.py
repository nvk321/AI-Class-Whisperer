import os, sys

pdf_path = r'D:\\Projects\\AI-Class-Whisperer\\goal\\Handwritten Notes Artificial Intelligence Introduction.pdf'
print('pdf exists:', os.path.exists(pdf_path))

# Try backend OCR (image-aware) first; if it returns short/empty text, try legacy pdf_utils
try:
    from backend.ocr import extract_text
    print('Using backend.ocr.extract_text on pdf_path (may expect image input).')
    txt = extract_text(pdf_path)
    print('backend.extract_text returned length:', len(txt or ''))
    if txt and len(txt.strip())>100:
        print('---EXTRACT (truncated)---')
        print((txt or '')[:2000])
        raise SystemExit(0)
    else:
        print('backend.extract_text returned short/empty text; will try legacy pdf_utils fallback.')
except Exception as e:
    print('backend.extract_text attempt failed or was short:', e)

# Try legacy pdf_utils (uses pypdf and falls back to PyMuPDF+pytesseract)
legacy_mod_path = os.path.join(os.getcwd(), 'legacy', 'modules')
sys.path.insert(0, legacy_mod_path)
print('inserted legacy/modules into sys.path:', legacy_mod_path)
try:
    import pdf_utils
    print('Imported legacy pdf_utils; attempting extract_text_from_pdf...')
    txt2 = pdf_utils.extract_text_from_pdf(pdf_path)
    print('legacy.extract_text_from_pdf length:', len(txt2 or ''))
    print('---LEGACY EXTRACT (truncated)---')
    print((txt2 or '')[:4000])
except Exception as e:
    print('legacy pdf_utils.extract_text_from_pdf failed:', e)
    # Try rendering first page and feeding into backend.extract_text
    try:
        imgs = pdf_utils.pdf_to_images_pymupdf(pdf_path, dest_dir=os.path.join('uploads','smoke_test'))
        print('Rendered images count:', len(imgs))
        img0 = imgs[0]
        print('First image path:', img0)
        from backend.ocr import extract_text as image_extract
        text_img = image_extract(img0)
        print('Image OCR text length:', len(text_img or ''))
        print('---IMAGE OCR (truncated)---')
        print((text_img or '')[:4000])
    except Exception as e2:
        print('Rendering + image OCR failed:', e2)