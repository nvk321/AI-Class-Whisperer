import requests
import sys

fn = 'goal/Handwritten Notes Artificial Intelligence Introduction.pdf'
import os
url = 'http://127.0.0.1:8000/upload'

with open(fn, 'rb') as f:
    # send only the base filename so server doesn't get a path in file.filename
    files = {'file': (os.path.basename(fn), f, 'application/pdf')}
    data = {'title': 'goal-import-test', 'is_handwritten': 'true'}
    try:
        r = requests.post(url, files=files, data=data, timeout=600)
        print('STATUS', r.status_code)
        print(r.text[:8000])
    except Exception as e:
        print('REQUEST FAILED', e)
        sys.exit(1)
