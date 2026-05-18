from app.services.inclusive_check import check


def test_clean_text():
    result = check("Welcome everyone — please join our event!")
    assert result["ok"] is True
    assert result["issues"] == []


def test_flags_gendered_address():
    result = check("Hey guys, our hackathon starts Saturday.")
    assert result["ok"] is False
    assert any(issue["label"] == "gendered_address" for issue in result["issues"])


def test_flags_loaded_term():
    result = check("Add to the blacklist of disallowed words.")
    labels = {i["label"] for i in result["issues"]}
    assert "loaded_term" in labels
