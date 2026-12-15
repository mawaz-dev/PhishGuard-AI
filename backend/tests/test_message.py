from email.message import EmailMessage
import pytest

from app.message import inspect_message, InvalidMessage, MAX_LINKS, MAX_PARTS


def test_message_extracts_plain_and_html_links_without_echoing_input():
    m=EmailMessage()
    m["From"]="Synthetic <user@example.test>"
    m["Reply-To"]="reply@example.invalid"
    m["Subject"]="private subject"
    m.set_content("Visit https://example.test/path?q=private.\n")
    m.add_alternative('<a href="https://example.test/path?q=private">click</a><a href="http://127.0.0.1">link</a>'
                      '<img src="https://not-fetched.test/image">',subtype="html")
    m.add_attachment(b"https://attachment.test",maintype="application",subtype="octet-stream",filename="a.bin")
    result=inspect_message(m.as_string())
    assert result["reply_to_domain_mismatch"]
    assert result["attachment_count"]==1
    assert result["link_count"]==2
    assert "private" not in str(result) and "example.test" not in str(result)
    assert result["url_features"][1]["ip_literal"]


def test_sender_domain_comparison_is_not_authentication():
    result=inspect_message("From: a@example.test\nReply-To: b@EXAMPLE.TEST\n\nText only")
    assert result["sender_domain_present"] and result["reply_to_domain_present"]
    assert not result["reply_to_domain_mismatch"] and not result["link_count"]


def test_link_cap_and_deduplication():
    raw="Subject: Demo\n\n" + " ".join(f"https://example.test/{i}" for i in range(MAX_LINKS+3))
    result=inspect_message(raw)
    assert result["links_truncated"] and result["link_count"]==MAX_LINKS


def test_mime_budget_and_message_size():
    m=EmailMessage()
    m.set_content("First")
    for i in range(MAX_PARTS):
        m.add_alternative("safe",subtype="html")
    with pytest.raises(InvalidMessage):
        inspect_message(m.as_string())
    with pytest.raises(InvalidMessage):
        inspect_message("x"*65537)


def test_ipv6_and_valid_link_budget():
    message = "Subject: Demo\n\n" + " ".join(
        ["http://[::1]"] + [f"https://example.test/{i}" for i in range(MAX_LINKS-1)]
        + ["http://invalid_host.test"]
    )
    result = inspect_message(message)
    assert result["url_features"][0]["ip_literal"]
    assert result["link_count"] == MAX_LINKS
    assert not result["links_truncated"]
