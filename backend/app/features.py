"""Offline URL structure features. Never resolve, navigate or fetch a URL."""
from ipaddress import ip_address
import re
from urllib.parse import urlsplit

MAX_URL = 2048
HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
PERCENT_ESCAPE = re.compile(r"%[0-9a-fA-F]{2}")


class InvalidURL(ValueError):
    pass


def url_features(value: str) -> dict:
    if (not isinstance(value,str) or not 1 <= len(value) <= MAX_URL
            or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value)
            or "\\" in value):
        raise InvalidURL("Expected a bounded absolute HTTP(S) URL.")
    try:
        parts = urlsplit(value)
        host = parts.hostname
        port = parts.port
        if parts.scheme not in ("http","https") or not host:
            raise InvalidURL()
        host = host.removesuffix(".")
        if not host or "%" in host:
            raise InvalidURL()
        try:
            address = ip_address(host)
        except ValueError:
            address = None
        if address is None:
            # The standard-library IDNA codec is a structural transform only.
            ascii_host = host.encode("idna").decode("ascii").lower()
            labels = ascii_host.split(".")
            if len(ascii_host)>253 or not all(HOST_LABEL.fullmatch(label) for label in labels):
                raise InvalidURL()
            label_count = len(labels)
            punycode = any(label.startswith("xn--") for label in labels)
        else:
            label_count = 0
            punycode = False
    except (ValueError,UnicodeError):
        raise InvalidURL("Expected a bounded absolute HTTP(S) URL.") from None
    return {
        "length":len(value),
        "https":parts.scheme == "https",
        "ip_literal":address is not None,
        "userinfo_present":parts.username is not None,
        "nondefault_port": port is not None and port != (443 if parts.scheme == "https" else 80),
        "host_labels":label_count,
        "internationalized_host":punycode or not host.isascii(),
        "path_segments":sum(bool(segment) for segment in parts.path.split("/")),
        "query_present":bool(parts.query),
        "fragment_present":bool(parts.fragment),
        "encoded_sequences":len(PERCENT_ESCAPE.findall(value)),
    }
