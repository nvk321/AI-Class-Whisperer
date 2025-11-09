"""Light wrapper for calling an LLM (ChatGPT/OpenAI) to clean/ refine OCR output.

This file uses lazy imports so the project doesn't require openai unless used.
Set OPENAI_API_KEY in your environment or use a provider compatible with the
openai library.
"""
import os
from typing import Optional


def refine_text_with_openai(raw_text: str, model: Optional[str] = None) -> str:
    """Send the OCR text to an LLM to clean and correct extraction artifacts.

    Returns the cleaned text string.
    """
    try:
        import openai
    except Exception as e:
        raise ImportError("OpenAI Python library not installed. Install with `pip install openai`.") from e

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is not set.")

    model = model or os.environ.get("OPENAI_MODEL") or "gpt-3.5-turbo"

    # Build a short prompt that asks the LLM to clean, correct and reformat
    system = (
        "You are a helpful text-cleaning assistant. Given raw OCR output from a user's handwritten/scanned notes, "
        "clean it up: correct obvious OCR errors, fix spacing and punctuation, restore paragraphs and lists, "
        "and output clear, readable text preserving original meaning. Do not add new facts."
    )

    user = (
        "Clean and correct the following OCR text. Return only the cleaned text (no commentary):\n\n" + raw_text
    )

    # Decide which client API to use based on openai package version
    try:
        try:
            # Python 3.8+: use importlib.metadata
            from importlib.metadata import version as _version
        except Exception:
            from importlib_metadata import version as _version

        pkg_ver = _version("openai")
        major = int(pkg_ver.split('.')[0])
    except Exception:
        # if we can't determine version, fall back to trying new API first
        major = None

    if major is None or major >= 1:
        # new OpenAI client
        try:
            from openai import OpenAI

            # New OpenAI client reads credentials from environment (OPENAI_API_KEY)
            client = OpenAI()
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                max_tokens=2000,
                temperature=0.0,
            )
            out = resp.choices[0].message.content.strip()
            return out
        except Exception as e:
            # If the new OpenAI client fails (environment/proxies or SDK mismatch),
            # try a lightweight HTTP fallback using requests to call the REST API.
            try:
                import requests

                api_key = os.environ.get("OPENAI_API_KEY")
                if not api_key:
                    raise RuntimeError("OPENAI_API_KEY is not set for HTTP fallback")
                url = "https://api.openai.com/v1/chat/completions"
                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "max_tokens": 2000,
                    "temperature": 0.0,
                }
                r = requests.post(url, headers=headers, json=payload, timeout=60)
                r.raise_for_status()
                j = r.json()
                out = j["choices"][0]["message"]["content"].strip()
                return out
            except Exception as e2:
                raise RuntimeError(f"LLM call failed using OpenAI client and HTTP fallback: {e}; fallback error: {e2}") from e2
    else:
        # legacy openai package
        try:
            openai.api_key = api_key
            resp = openai.ChatCompletion.create(
                model=model,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                max_tokens=2000,
                temperature=0.0,
            )
            out = resp.choices[0].message.content.strip()
            return out
        except Exception as e:
            raise RuntimeError(f"LLM call failed using legacy openai API: {e}") from e
