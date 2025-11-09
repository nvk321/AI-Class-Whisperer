import random
import re


def _sentences(text):
    s = re.split(r'(?<=[.!?])\s+', text)
    return [x.strip() for x in s if x.strip()]


def generate_flashcards(text, max_cards=10):
    sents = _sentences(text)
    if not sents:
        return []
    # heuristics: pick longer sentences
    sents_sorted = sorted(sents, key=lambda x: -len(x))
    chosen = sents_sorted[:max_cards]
    cards = []
    for sent in chosen:
        words = [w for w in re.findall(r"\w{4,}", sent)]
        if not words:
            continue
        answer = random.choice(words)
        question = sent.replace(answer, "_____", 1)
        cards.append({"q": question, "a": answer})
    return cards


def generate_mcqs(text, max_q=5):
    sents = _sentences(text)
    if not sents:
        return []
    chosen = sents[:max_q]
    mcqs = []
    for sent in chosen:
        words = [w for w in re.findall(r"\w{4,}", sent)]
        if not words:
            continue
        answer = random.choice(words)
        question = sent.replace(answer, '_____')
        # simple distractors: other words from the doc
        distractors = random.sample(words + [w[::-1] for w in words], min(3, len(words)))
        options = distractors + [answer]
        random.shuffle(options)
        mcqs.append({"q": question, "options": options, "answer": answer})
    return mcqs

