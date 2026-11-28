from ant1p1d0r.moderation.links import LinkAnalyzer, extract_domains


def test_extract_domains_normalizes_hosts():
    assert extract_domains("visit https://Example.COM/path and www.sub.example.org") == [
        "example.com", "sub.example.org"
    ]


def test_blocklist_matches_subdomains_not_suffix_spoofs():
    analyzer = LinkAnalyzer()
    assert analyzer.inspect("https://sub.example.com", ("example.com",))
    assert not analyzer.inspect("https://notexample.com", ("example.com",))
