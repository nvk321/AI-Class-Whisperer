import os
from typing import List

_summ_pipeline = None


def get_summarizer():
    global _summ_pipeline
    if _summ_pipeline is None:
        try:
            # lazy import transformers pipeline to avoid heavy import at module import time
            from transformers import pipeline
            _summ_pipeline = pipeline("text2text-generation", model="google/flan-t5-small", device=-1)
        except Exception:
            _summ_pipeline = None
    return _summ_pipeline


def chunk_text(text: str, max_chars: int = 1500):
    parts = []
    cur = ""
    for paragraph in text.split("\n"):
        if len(cur) + len(paragraph) + 1 > max_chars:
            if cur:
                parts.append(cur)
            cur = paragraph
        else:
            cur = cur + "\n" + paragraph if cur else paragraph
    if cur:
        parts.append(cur)
    return parts


def summarize_text(text: str):
    """Return a dict with 'quick' and 'full' summaries. Uses HF Flan-T5 small if available, else a naive extractive fallback."""
    if not text or not text.strip():
        return {"quick": "", "full": ""}

    summarizer = get_summarizer()
    parts = chunk_text(text)
    outputs = []
    if summarizer:
        for p in parts:
            prompt = f"Summarize the following student note into teacher-style bullets and a short paragraph:\n\n{p}"
            res = summarizer(prompt, max_length=200, do_sample=False)
            # transformers' text2text returns different keys for different pipelines; handle both
            if isinstance(res, list) and len(res) and isinstance(res[0], dict):
                gen_text = res[0].get("generated_text") or res[0].get("summary_text") or list(res[0].values())[0]
            else:
                gen_text = str(res)
            outputs.append(gen_text)
        full = "\n\n".join(outputs)
        quick = "\n".join([o.split(". ")[0] for o in outputs])
        return {"quick": quick, "full": full}
    else:
        # naive fallback: take top-k sentences by length
        sents = [s.strip() for s in text.replace("\n", " ").split('.') if s.strip()]
        top = sorted(sents, key=lambda s: -len(s))[:5]
        quick = "; ".join([t for t in top[:3]])
        full = "\n\n".join(top)
        return {"quick": quick, "full": full}

