import os, requests, json, sys

url = os.environ.get("REMOTE_REFINER_URL")
key = os.environ.get("REMOTE_REFINER_KEY")
model = os.environ.get("REMOTE_REFINER_MODEL", "meta-llama/llama-3.3-70b-instruct:free")

if not (url and key):
    print("REMOTE_REFINER_URL or REMOTE_REFINER_KEY not set")
    sys.exit(2)

headers = {
    "Authorization": f"Bearer {key}",
    "Content-Type": "application/json"
}
payload = {
    "model": model,
    "messages": [
        {"role": "user", "content": "Refine this short OCR snippet: 'Ths is a tset.'"}
    ],
    "temperature": 0.0,
    "max_tokens": 200
}
try:
    r = requests.post(url, headers=headers, json=payload, timeout=60)
    r.raise_for_status()
    j = r.json()
    # Try common response shapes
    if isinstance(j, dict) and j.get("choices"):
        # openai-like
        choice = j["choices"][0]
        content = None
        if isinstance(choice, dict):
            msg = choice.get("message") or {}
            content = msg.get("content") or choice.get("text") or choice.get("output")
        else:
            content = getattr(choice, "message", None) and getattr(choice.message, "content", None)
        print("REFINED:", content)
    elif "output" in j:
        print("REFINED (output):", j["output"])
    else:
        print("RAW RESPONSE:", json.dumps(j)[:1000])
except Exception as e:
    print("Request failed:", e)
    if 'r' in locals():
        print("Status:", getattr(r, 'status_code', None), getattr(r, 'text', None)[:1000])