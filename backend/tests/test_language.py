from app.language import language_counts
from app.message import inspect_message
from app.dataset import vector, FEATURE_NAMES
from app.learning import train


def test_html_visible_text_only_and_non_echo():
    counts = language_counts("<script>urgent urgent</script><b>Account today!</b>",html=True)
    assert counts == {"word_count":2,"urgency_terms":1,"account_terms":1,"exclamation_count":1}
    result=inspect_message("Subject: Demo\n\nAccount today! private")
    assert result["language"]["urgency_terms"]==1
    assert "private" not in str(result)


def test_schema_and_ablation():
    v = vector(message="Subject: Demo\n\nAccount is urgent!")
    assert v[FEATURE_NAMES.index("urgency_terms")] == 1
    model,report=train()
    assert model["schema_version"]=="2"
    assert sum(report["without_language"]["confusion"].values())==report["test_rows"]
