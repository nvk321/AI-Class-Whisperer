import os
import sys
from pathlib import Path

# Ensure project root is on sys.path so we can import modules.*
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

INPUT = Path(__file__).parent / 'sample_input.txt'

if not INPUT.exists():
    print('Input file not found:', INPUT)
    sys.exit(2)

text = INPUT.read_text(encoding='utf-8')

# Try to import the local LLM wrapper
try:
    from modules.llm import refine_text_with_openai
except Exception as e:
    print('LLM module import failed (is openai installed?):', e)
    sys.exit(3)

# Ensure OPENAI_API_KEY present
if not os.environ.get('OPENAI_API_KEY'):
    print('OPENAI_API_KEY is not set in the environment. Set it and re-run.')
    sys.exit(4)

print('Calling OpenAI to refine text (this will use your OPENAI_API_KEY)...')
try:
    out = refine_text_with_openai(text)
    print('\n----- REFINED TEXT -----\n')
    print(out)
    print('\n----- END -----\n')
except Exception as e:
    print('Refinement failed:', e)
    sys.exit(5)
