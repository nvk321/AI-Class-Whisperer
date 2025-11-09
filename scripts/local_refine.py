from pathlib import Path
import re
import sys

# Ensure project root is on sys.path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from modules import summarizer

p = Path(__file__).parent / 'sample_input.txt'
text = p.read_text(encoding='utf-8')

def simple_clean(t: str) -> str:
    # Remove weird control chars
    t = t.replace('\x00', ' ')
    # Normalize spaces
    t = re.sub(r"[\t\r]+", " ", t)
    # Remove repeated short header words like CLASSTIME, Page No, Date repeated lines
    t = re.sub(r"(?m)^(CLASSTIME|Page No\.|Page No|Date|NOTE:?)\s*$", "", t)
    # Remove isolated single letters on their own lines
    t = re.sub(r"(?m)^\s*[A-Za-z]\s*$", "", t)
    # Replace multiple newlines with double newline
    t = re.sub(r"\n{3,}", "\n\n", t)
    # Fix common OCR artifacts: replace multiple consecutive non-alphanumerics
    t = re.sub(r"[^\w\s\.,;:()\-']+", " ", t)
    # Fix spacing around punctuation
    t = re.sub(r"\s+([\.,;:\)])", r"\1", t)
    t = re.sub(r"([\(])\s+", r"\1", t)
    # Trim lines
    lines = [ln.strip() for ln in t.splitlines() if ln.strip()]
    # Join with single newline, but try to preserve paragraphs by merging short lines
    out_lines = []
    buf = ''
    for ln in lines:
        if not buf:
            buf = ln
        elif len(buf) + 1 + len(ln) <= 80:
            buf = buf + ' ' + ln
        else:
            out_lines.append(buf)
            buf = ln
    if buf:
        out_lines.append(buf)
    return '\n\n'.join(out_lines)

cleaned = simple_clean(text)
print('\n----- CLEANED TEXT (local heuristics) -----\n')
print(cleaned[:3000])
print('\n----- END CLEANED (truncated) -----\n')

# produce a fallback summary
summary = summarizer.summarize_text(cleaned)
print('--- QUICK SUMMARY ---\n')
print(summary.get('quick'))
print('\n--- FULL SUMMARY ---\n')
print(summary.get('full'))
