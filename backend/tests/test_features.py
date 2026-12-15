import pytest

from app.features import url_features, InvalidURL


def test_url_features_are_structural():
    assert url_features("https://example.test/path?q=x") == {
        "length":len("https://example.test/path?q=x"),"https":True,"ip_literal":False,
        "userinfo_present":False,"nondefault_port":False,"host_labels":2,
        "internationalized_host":False,"path_segments":1,"query_present":True,
        "fragment_present":False,"encoded_sequences":0}


def test_features_distinguish_credential_like_structure_without_echo():
    result=url_features("http://demo:private@127.0.0.1:8080/%41#fragment")
    assert result["userinfo_present"] and result["ip_literal"] and result["nondefault_port"]
    assert result["encoded_sequences"] == 1
    assert "private" not in str(result)


def test_unicode_and_ipv6():
    assert url_features("https://bücher.test")["internationalized_host"]
    assert url_features("http://[::1]")["ip_literal"]
    assert url_features("https://xn--bcher-kva.test")["internationalized_host"]


@pytest.mark.parametrize("url",["file:///tmp/a","javascript:alert(1)","//example.test","https://",
                                "https://example.test:99999","https://a..test","https://a.test/\n",
                                "https://a.test\\x","https://%65xample.test","https://[bad]","x"*2049])
def test_invalid_urls(url):
    with pytest.raises(InvalidURL):
        url_features(url)
