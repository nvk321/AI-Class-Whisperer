"""Process PDFs under the `goal/` folder and save OCR + refined outputs.

This is a convenience CLI so you can run the full pipeline without starting
the FastAPI server. It respects `.env` (loaded via python-dotenv) so you
can store API keys in a local `.env` file.
"""
import os
import sys
import glob
import json

# Ensure repo root is on sys.path so imports like `from backend.ocr` work when
# this script is run directly (python scripts/process_goal.py).
REPO_ROOT = os.path.dirname(os.path.dirname(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from backend.ocr import extract_text_with_meta

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass


def main():
    repo_root = os.path.dirname(os.path.dirname(__file__))
    goal_dir = os.path.join(repo_root, 'goal')
    out_dir = os.path.join(repo_root, 'data')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, 'goal_results.json')

    pattern = os.path.join(goal_dir, '*.pdf')
    files = glob.glob(pattern)
    results = []
    for f in files:
        print('Processing', f)
        try:
            text, method, details = extract_text_with_meta(f, prefer_vision=True)
        except Exception as e:
            text = ''
            method = 'error'
            details = {'error': str(e)}

        results.append({
            'file': os.path.basename(f),
            'method': method,
            'details': details,
            'refined_text': text,
        })

    with open(out_path, 'w', encoding='utf-8') as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2)

    print('Wrote', out_path)


if __name__ == '__main__':
    main()
