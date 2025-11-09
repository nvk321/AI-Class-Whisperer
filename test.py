import os, sys
key = os.environ.get('OPENAI_API_KEY')
if not key:
    print("OPENAI_API_KEY not found")
    sys.exit(2)
try:
    import openai
except Exception as e:
    print("openai package not installed:", e)
    sys.exit(3)
openai_api_key = key
try:
    # Support both openai>=1.0.0 and older 0.28-style SDKs.
    prompt = [{"role": "user", "content": "Say hi in one word."}]
    model = "gpt-3.5-turbo"
    # Try new-style client first; if it fails, fall back to legacy SDK; if that fails, surface both errors.
    last_err = None
    if hasattr(openai, 'OpenAI'):
        try:
            openai.api_key = openai_api_key
            client = openai.OpenAI()
            resp = client.chat.completions.create(model=model, messages=prompt, max_tokens=5)
        except Exception as e_new:
            last_err = e_new
            # try legacy API if present
            try:
                openai.api_key = openai_api_key
                resp = openai.ChatCompletion.create(model=model, messages=prompt, max_tokens=5)
            except Exception as e_old:
                # Try direct HTTP call as a last-resort fallback (avoids SDK issues)
                try:
                    import requests
                    headers = {"Authorization": f"Bearer {openai_api_key}", "Content-Type": "application/json"}
                    payload = {
                        "model": model,
                        "messages": prompt,
                        "max_tokens": 5,
                        "temperature": 0.0,
                    }
                    r = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload, timeout=30)
                    try:
                        j = r.json()
                    except Exception:
                        j = {"status_code": r.status_code, "text": r.text}
                    if r.status_code >= 400:
                        raise Exception(f"HTTP error {r.status_code}: {j}")
                    resp = j
                except Exception as e_http:
                    raise Exception(f"openai new-client error: {e_new}; legacy error: {e_old}; http fallback error: {e_http}")
    else:
        openai.api_key = openai_api_key
        resp = openai.ChatCompletion.create(model=model, messages=prompt, max_tokens=5)

    # extract content robustly across response shapes
    content = None
    try:
        if isinstance(resp, dict):
            choices = resp.get('choices') or []
        else:
            choices = getattr(resp, 'choices', None) or []
        if choices:
            first = choices[0]
            if isinstance(first, dict):
                msg = first.get('message') or {}
                content = (msg.get('content') if isinstance(msg, dict) else None) or first.get('text')
            else:
                # object-like
                msg = getattr(first, 'message', None)
                if msg:
                    content = getattr(msg, 'content', None) or (msg.get('content') if isinstance(msg, dict) else None)
                else:
                    content = getattr(first, 'text', None)
    except Exception:
        content = None

    if not content:
        print('OpenAI test failed: empty response')
        sys.exit(4)
    print("OpenAI API test OK. Example reply:", content.strip())
except Exception as e:
    print("OpenAI test failed:", str(e))
    sys.exit(4)