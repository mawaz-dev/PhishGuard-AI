"""Bounded passive RFC 5322/MIME inspection; no attachment or remote processing."""
from email import policy
from email.errors import MessageError
from email.parser import BytesParser
from html.parser import HTMLParser
import re

from app.features import InvalidURL, url_features
from app.language import NLP_FIELDS, language_counts

MAX_MESSAGE_BYTES = 65536
MAX_PARTS = 32
MAX_LINKS = 30
MAX_DEPTH = 8
MAX_DECODED = 65536
URL = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)


class InvalidMessage(ValueError):
    pass


class LinkCollector:
    def __init__(self):
        self.links = {}
        self.truncated = False

    def add(self, candidate):
        if not isinstance(candidate,str):
            return
        if candidate in self.links:
            return
        try:
            features = url_features(candidate)
        except InvalidURL:
            return
        if len(self.links) >= MAX_LINKS:
            self.truncated = True
            return
        self.links[candidate] = features

    def text(self,value):
        for match in URL.finditer(value):
            self.add(match.group().rstrip(".,);"))


class HTMLLinks(HTMLParser):
    def __init__(self, collector):
        super().__init__(convert_charrefs=True)
        self.collector = collector

    def handle_starttag(self,tag,attrs):
        if tag == "a":
            for key,value in attrs:
                if key == "href":
                    self.collector.add(value)


def domain_set(header):
    if header is None:
        return set()
    return {a.domain.lower().rstrip(".") for a in getattr(header,"addresses",()) if a.domain}


def inspect_message(raw: str) -> dict:
    try:
        encoded = raw.encode("utf-8")
    except UnicodeError:
        raise InvalidMessage("Invalid message encoding.") from None
    if not 1 <= len(encoded) <= MAX_MESSAGE_BYTES:
        raise InvalidMessage("Message exceeds the supported byte budget.")
    try:
        message = BytesParser(policy=policy.default).parsebytes(encoded)
        sender = domain_set(message.get("From"))
        reply = domain_set(message.get("Reply-To"))
        links = LinkCollector()
        language = dict.fromkeys(NLP_FIELDS, 0)
        stack = [(message,0)]
        count = attachments = decoded_bytes = 0
        while stack:
            part,depth = stack.pop()
            count += 1
            if count > MAX_PARTS or depth > MAX_DEPTH:
                raise InvalidMessage("Message exceeds the MIME structure budget.")
            if part.get_content_disposition() == "attachment" or part.get_filename() is not None:
                attachments += 1
                continue
            if part.get_content_maintype() == "message":
                # Embedded messages are not traversed.
                attachments += 1
                continue
            if part.is_multipart():
                stack.extend((child,depth+1) for child in reversed(list(part.iter_parts())))
                continue
            if part.get_content_type() not in ("text/plain","text/html"):
                continue
            payload = part.get_payload(decode=True) or b""
            decoded_bytes += len(payload)
            if decoded_bytes > MAX_DECODED:
                raise InvalidMessage("Message exceeds the decoded text budget.")
            try:
                value = payload.decode(part.get_content_charset() or "utf-8",errors="replace")
            except LookupError:
                value = payload.decode("utf-8",errors="replace")
            cues = language_counts(value, html=part.get_content_type()=="text/html")
            for key in NLP_FIELDS:
                language[key] = max(language[key], cues[key])
            if part.get_content_type() == "text/plain":
                links.text(value)
            else:
                parser = HTMLLinks(links)
                parser.feed(value)
                parser.close()
        return {"mime_parts":count,"attachment_count":attachments,
                "sender_domain_present":bool(sender),"reply_to_domain_present":bool(reply),
                "reply_to_domain_mismatch":bool(sender and reply and sender.isdisjoint(reply)),
                "has_subject":bool(message.get("Subject")),
                "link_count":len(links.links),"links_truncated":links.truncated,
                "url_features":list(links.links.values()),"language":language}
    except InvalidMessage:
        raise
    except (ValueError,TypeError,LookupError,RecursionError,UnicodeError,IndexError,AttributeError,MessageError,OverflowError):
        raise InvalidMessage("Message could not be parsed within the supported format.") from None
