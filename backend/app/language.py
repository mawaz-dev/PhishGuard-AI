"""Bounded language cues, without retaining text or generating messages."""
import re
from html.parser import HTMLParser

NLP_FIELDS = ("word_count", "urgency_terms", "account_terms", "exclamation_count")
WORD = re.compile(r"\b[a-zA-Z]+\b")
URGENT = frozenset({"urgent","immediately","today","deadline"})
ACCOUNT = frozenset({"account","verify","password","security"})


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script","style"}:
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in {"script","style"} and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.chunks.append(data)


def language_counts(text, html=False):
    if html:
        parser = VisibleText()
        parser.feed(text)
        parser.close()
        text = " ".join(parser.chunks)
    words = WORD.findall(text.lower())
    return {"word_count":len(words),"urgency_terms":sum(w in URGENT for w in words),
            "account_terms":sum(w in ACCOUNT for w in words),
            "exclamation_count":text.count("!")}
