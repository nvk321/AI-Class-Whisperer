import os
from backend.ocr import extract_text_with_meta

pdf_path = r'D:\Projects\AI-Class-Whisperer\goal\Handwritten Notes Artificial Intelligence Introduction.pdf'
print('pdf exists:', os.path.exists(pdf_path))
text, method, details = extract_text_with_meta(pdf_path)
print('method:', method)
print('details:', details)
print('text length:', len(text or ''))
print('---EXTRACT (first 2000 chars)---')
print((text or '')[:2000])
