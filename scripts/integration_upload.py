import requests
import os

BACKEND = os.environ.get('BACKEND_URL', 'http://127.0.0.1:8000')
FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'minimal-document.pdf')

def main():
    url = f"{BACKEND}/upload"
    print('Posting to', url)
    with open(FILE, 'rb') as f:
        files = {'file': ('minimal-document.pdf', f, 'application/pdf')}
        data = {
            'title': 'Integration Test Note',
            'subject': 'Test',
            'uploader': 'integration-script',
            'is_handwritten': 'true'
        }
        try:
            resp = requests.post(url, files=files, data=data, timeout=300)
        except Exception as e:
            print('Request failed:', e)
            return
    print('Status:', resp.status_code)
    try:
        j = resp.json()
    except Exception as e:
        print('Failed to parse JSON:', e)
        print(resp.text[:1000])
        return
    print('Response JSON keys:', list(j.keys()))
    print('ocr_method:', j.get('ocr_method'))
    print('ocr_details keys:', list((j.get('ocr_details') or {}).keys()))
    print('refined_text present:', bool(j.get('refined_text')))
    print('text length:', len(j.get('text') or ''))

if __name__ == '__main__':
    main()
