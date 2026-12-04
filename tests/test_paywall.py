from newsbrief.paywall import is_paywalled, load_paywalls


def test_domain_and_subdomain():
    e = ["ft.com"]
    assert is_paywalled("https://www.ft.com/x", e)
    assert is_paywalled("https://markets.ft.com/y", e)
    assert not is_paywalled("https://draft.com/z", e)


def test_path_prefix():
    e = ["spiegel.de/plus"]
    assert is_paywalled("https://www.spiegel.de/plus/a", e)
    assert not is_paywalled("https://www.spiegel.de/auto/b", e)
    assert not is_paywalled("https://www.spiegel.de/plusminus", e)


def test_empty_url_not_paywalled():
    assert not is_paywalled("", ["ft.com"])
    assert not is_paywalled(None, ["ft.com"])


def test_comments_ignored(tmp_path):
    p = tmp_path / "p.txt"
    p.write_text("# comment\n\nFT.com  \nwsj.com # inline\n", encoding="utf-8")
    assert load_paywalls(p) == ["ft.com", "wsj.com"]
