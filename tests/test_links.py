from ant1p1d0r.moderation.links import LinkAnalyzer, extract_domains


def test_extract_domains_normalizes_hosts():
    assert extract_domains("visit https://Example.COM/path and www.sub.example.org") == [
        "example.com", "sub.example.org"
    ]


def test_extract_bare_domains_and_trim_punctuation():
    assert extract_domains("Check erlcrussia.com/wiki, then example.org.") == [
        "erlcrussia.com", "example.org"
    ]


def test_email_addresses_are_not_treated_as_links():
    assert extract_domains("Contact moderator@example.com for help") == []


def test_blocklist_matches_subdomains_not_suffix_spoofs():
    analyzer = LinkAnalyzer()
    assert analyzer.inspect("https://sub.example.com", ("example.com",))
    assert not analyzer.inspect("https://notexample.com", ("example.com",))


def test_blocklist_detects_bare_domain():
    analyzer = LinkAnalyzer()
    assert analyzer.inspect("This site is example.com.", ("example.com",))
