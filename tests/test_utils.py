from modules import summarizer


def test_summarize_empty():
    out = summarizer.summarize_text("")
    assert out["quick"] == "" and out["full"] == ""


def test_summarize_short():
    txt = "This is a test. It checks summarization working. It should return something concise."
    out = summarizer.summarize_text(txt)
    assert isinstance(out, dict)
