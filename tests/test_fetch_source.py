"""Tests for scripts/fetch_source.py — Phase 4 escalating fetcher.

The load-bearing tests here are the robots.txt ones. That check fails open: when
parsing breaks, every verdict silently becomes "allowed", which reads identically
to a site that never restricted anything. So the fixture is a *positive control* —
a robots.txt known to disallow AI crawlers — and the test asserts the detector
sees the restriction, not merely that it returns without raising.
"""

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import fetch_source as fs  # noqa: E402

# Shaped after the real nytimes.com/robots.txt: a permissive `*` section plus
# targeted AI-crawler exclusions. This is the case the tool exists to report on.
ROBOTS_AI_BLOCKED = b"""# Content is made available for personal, non-commercial use.
User-agent: *
Allow: /
Disallow: /search

User-agent: GPTBot
Disallow: /

User-agent: ClaudeBot
Disallow: /

User-agent: CCBot
Disallow: /
"""

ROBOTS_BLOCKS_EVERYONE = b"""User-agent: *
Disallow: /
"""

ROBOTS_OPEN = b"""User-agent: *
Allow: /
"""

URL = "https://example.com/section/technology"


def robots_source(body, status=200):
    """Injectable fetch stub returning a robots.txt body as scrapling would: bytes."""

    def _fetch(robots_url, timeout):
        return status, body

    return _fetch


# --- decode ---------------------------------------------------------------


def test_decode_robots_accepts_bytes():
    """str(bytes) yields "b'...'" — a junk single line that parses to zero rules."""
    decoded = fs.decode_robots(ROBOTS_OPEN)
    assert decoded.startswith("User-agent: *")
    assert not decoded.startswith("b'")


def test_decode_robots_passes_through_str():
    assert fs.decode_robots("User-agent: *\n").startswith("User-agent")


def test_decode_robots_survives_bad_encoding():
    assert "User-agent" in fs.decode_robots(b"User-agent: *\n# caf\xe9\n")


# --- robots verdicts ------------------------------------------------------


def test_ai_exclusion_is_reported():
    """Positive control: this robots.txt definitely blocks GPTBot/ClaudeBot/CCBot."""
    v = fs.check_robots(
        URL, "deepdive-research", 10, fetch=robots_source(ROBOTS_AI_BLOCKED)
    )
    assert v["fetched"] is True
    assert v["error"] == ""
    assert set(v["ai_disallowed"]) >= {"GPTBot", "ClaudeBot", "CCBot"}


def test_generic_client_still_allowed_when_only_ai_is_excluded():
    """The two verdicts are independent: `*` permits us, AI tokens are excluded."""
    v = fs.check_robots(
        URL, "deepdive-research", 10, fetch=robots_source(ROBOTS_AI_BLOCKED)
    )
    assert v["allowed"] is True
    assert v["ai_disallowed"]


def test_site_wide_exclusion_blocks_us():
    v = fs.check_robots(
        URL, "deepdive-research", 10, fetch=robots_source(ROBOTS_BLOCKS_EVERYONE)
    )
    assert v["allowed"] is False


def test_open_robots_reports_nothing_blocked():
    """Negative control — proves the detector is not simply always reporting a block."""
    v = fs.check_robots(URL, "deepdive-research", 10, fetch=robots_source(ROBOTS_OPEN))
    assert v["allowed"] is True
    assert v["ai_disallowed"] == []


def test_missing_robots_is_not_a_restriction():
    v = fs.check_robots(
        URL, "deepdive-research", 10, fetch=robots_source(b"", status=404)
    )
    assert v["allowed"] is True
    assert v["fetched"] is False
    assert "404" in v["error"]


def test_robots_fetch_network_error_fails_closed():
    """RFC 9309 §2.3.1.4: unreachable robots.txt means assume disallow, not allow."""

    def boom(robots_url, timeout):
        raise TimeoutError("nope")

    v = fs.check_robots(URL, "deepdive-research", 10, fetch=boom)
    assert v["allowed"] is False
    assert v["unreachable"] is True
    assert "TimeoutError" in v["error"]


def test_robots_404_is_not_a_restriction():
    """RFC 9309 §2.3.1.3: a missing robots.txt (404/410) means the client may crawl."""
    v = fs.check_robots(
        URL, "deepdive-research", 10, fetch=robots_source(b"", status=404)
    )
    assert v["allowed"] is True
    assert v["unreachable"] is False
    assert "404" in v["error"]


def test_robots_410_is_not_a_restriction():
    v = fs.check_robots(
        URL, "deepdive-research", 10, fetch=robots_source(b"", status=410)
    )
    assert v["allowed"] is True
    assert v["unreachable"] is False


def test_robots_5xx_fails_closed():
    """A server error is not "no robots.txt" — it is "we could not find out"."""
    v = fs.check_robots(
        URL, "deepdive-research", 10, fetch=robots_source(b"", status=503)
    )
    assert v["allowed"] is False
    assert v["unreachable"] is True
    assert "503" in v["error"]


def test_frontmatter_flags_unreachable_robots():
    outcome = fs.FetchOutcome("http", 200, GOOD, "ok")
    robots = fs.check_robots(URL, "u", 1, robots_source(b"", status=503))
    lines = fs.frontmatter_lines(fs.build_meta(URL, outcome, robots, [], False))
    assert "robots: unreachable" in lines


# --- classification -------------------------------------------------------

GOOD = "x" * (fs.MIN_CONTENT_CHARS + 1)


@pytest.mark.parametrize(
    "status,body,expected",
    [
        (200, GOOD, "ok"),
        (200, "short", "thin"),
        (401, GOOD, "auth-wall"),
        (402, GOOD, "auth-wall"),
        (403, GOOD, "antibot"),
        (429, GOOD, "error"),
        (500, GOOD, "error"),
        (404, GOOD, "error"),
        (None, "", "error"),
    ],
)
def test_classify_status_table(status, body, expected):
    assert fs.classify(status, body)[0] == expected


def test_block_page_beats_a_200():
    """The failure that motivates this function: a wall served with status 200."""
    verdict, note = fs.classify(200, "Just a moment..." + GOOD)
    assert verdict == "antibot"
    assert "just a moment" in note.lower()


def test_paywall_marker_classified_as_auth_wall():
    verdict, _ = fs.classify(200, "Sign in to read the full story. " + GOOD)
    assert verdict == "auth-wall"


def test_reuters_shaped_stub_is_not_content():
    """Real capture: reuters.com serves this 43-byte body under a 401."""
    verdict, _ = fs.classify(401, "Please enable JS and disable any ad blocker")
    assert verdict == "antibot"


# --- ladder ---------------------------------------------------------------


def make_tier(name, outcome):
    return lambda url, timeout: outcome


def test_ladder_stops_at_first_success(monkeypatch):
    calls = []

    def http(url, timeout):
        calls.append("http")
        return fs.FetchOutcome("http", 200, GOOD, "ok")

    def browser(url, timeout):
        calls.append("browser")
        return fs.FetchOutcome("browser", 200, GOOD, "ok")

    monkeypatch.setitem(fs.TIERS, "http", http)
    monkeypatch.setitem(fs.TIERS, "browser", browser)
    best, trail = fs.run_ladder(URL, 10, None)
    assert best.tier == "http"
    assert calls == ["http"]
    assert len(trail) == 1


def test_ladder_escalates_past_antibot(monkeypatch):
    monkeypatch.setitem(
        fs.TIERS, "http", make_tier("http", fs.FetchOutcome("http", 403, "", "antibot"))
    )
    monkeypatch.setitem(
        fs.TIERS,
        "browser",
        make_tier("browser", fs.FetchOutcome("browser", 200, GOOD, "ok")),
    )
    best, trail = fs.run_ladder(URL, 10, None)
    assert best.ok and best.tier == "browser"
    assert [t["tier"] for t in trail] == ["http", "browser"]


def test_ladder_does_not_escalate_past_an_auth_wall(monkeypatch):
    """A login wall is a property of the site; a heavier browser cannot change it."""
    seen = []

    def http(url, timeout):
        seen.append("http")
        return fs.FetchOutcome("http", 401, "", "auth-wall")

    def browser(url, timeout):
        seen.append("browser")
        return fs.FetchOutcome("browser", 200, GOOD, "ok")

    monkeypatch.setitem(fs.TIERS, "http", http)
    monkeypatch.setitem(fs.TIERS, "browser", browser)
    best, _ = fs.run_ladder(URL, 10, None)
    assert seen == ["http"]
    assert best.verdict == "auth-wall"


def test_forced_tier_skips_the_ladder(monkeypatch):
    monkeypatch.setitem(
        fs.TIERS,
        "browser",
        make_tier("browser", fs.FetchOutcome("browser", 200, GOOD, "ok")),
    )
    _, trail = fs.run_ladder(URL, 10, "browser")
    assert [t["tier"] for t in trail] == ["browser"]


# --- metadata handed to the source file -----------------------------------


def test_blocked_fetch_never_reports_open_access():
    for verdict in ("auth-wall", "antibot", "error"):
        outcome = fs.FetchOutcome("http", 403, "", verdict)
        meta = fs.build_meta(
            URL,
            outcome,
            fs.check_robots(URL, "u", 1, robots_source(ROBOTS_OPEN)),
            [],
            False,
        )
        assert meta["access"] == "closed"
        assert meta["fetch_tier"] == "-"


def test_frontmatter_records_ai_exclusion():
    outcome = fs.FetchOutcome("http", 200, GOOD, "ok")
    robots = fs.check_robots(URL, "u", 1, robots_source(ROBOTS_AI_BLOCKED))
    lines = fs.frontmatter_lines(fs.build_meta(URL, outcome, robots, [], False))
    assert "access: OPEN" in lines
    assert "fetch_tier: http" in lines
    assert "GPTBot" in lines


def test_frontmatter_records_a_robots_override():
    outcome = fs.FetchOutcome("http", 200, GOOD, "ok")
    robots = fs.check_robots(URL, "u", 1, robots_source(ROBOTS_BLOCKS_EVERYONE))
    lines = fs.frontmatter_lines(fs.build_meta(URL, outcome, robots, [], True))
    assert "operator-overridden" in lines


def test_clean_fetch_adds_no_fetch_note():
    outcome = fs.FetchOutcome("http", 200, GOOD, "ok")
    robots = fs.check_robots(URL, "u", 1, robots_source(ROBOTS_OPEN))
    lines = fs.frontmatter_lines(fs.build_meta(URL, outcome, robots, [], False))
    assert "fetch_note" not in lines


# --- refusals are structural, not configurable ----------------------------


def test_no_cloudflare_or_captcha_solving_is_wired_up():
    """StealthyFetcher/solve_cloudflare is out of scope; keep it out of the source."""
    src = (REPO / "scripts" / "fetch_source.py").read_text(encoding="utf-8")
    code = "\n".join(
        line for line in src.splitlines() if not line.lstrip().startswith(("#", "*"))
    )
    assert "solve_cloudflare" not in code
    assert "StealthyFetcher" not in code


def test_only_the_two_declared_tiers_exist():
    assert sorted(fs.TIERS) == ["browser", "http"]


# --- fallback route resolution ------------------------------------------


ROUTES = fs.load_routes()


def test_routes_file_loads_and_is_populated():
    """A silently-empty map would make every block report 'no route known'."""
    assert ROUTES.get("version") == 1
    assert len(ROUTES.get("domains") or {}) >= 15
    assert ROUTES.get("wellknown_feeds")


def test_every_route_has_type_url_and_auth():
    for domain, entry in ROUTES["domains"].items():
        assert entry.get("routes"), f"{domain} has no routes"
        for route in entry["routes"]:
            assert route.get("type") in ("api", "feed"), f"{domain}: bad type"
            assert route.get("url", "").startswith("http"), f"{domain}: bad url"
            assert route.get("auth"), f"{domain}: auth not stated"


def test_kind_is_declared_and_valid():
    for domain, entry in ROUTES["domains"].items():
        assert entry.get("kind") in ("self", "proxy"), f"{domain}: bad kind"


@pytest.mark.parametrize(
    "url,expected",
    [
        ("https://stackoverflow.com/questions/tagged/python", "stackoverflow.com"),
        ("https://www.stackoverflow.com/q/1", "stackoverflow.com"),
        ("https://www.nytimes.com/section/technology", "nytimes.com"),
        ("https://www.reuters.com/technology/", "reuters.com"),
        ("https://old.reddit.com/r/MachineLearning/", "reddit.com"),
        ("https://news.ycombinator.com/item?id=1", "news.ycombinator.com"),
    ],
)
def test_resolve_matches_domain_and_subdomains(url, expected):
    key, entry = fs.resolve_routes(url, ROUTES)
    assert key == expected
    assert entry


def test_unlisted_domain_resolves_to_nothing():
    key, entry = fs.resolve_routes("https://example.invalid/page", ROUTES)
    assert key == ""
    assert entry == {}


def test_stackoverflow_route_is_keyless():
    """The measured case: HTML 403, API 200 without a key."""
    _, entry = fs.resolve_routes("https://stackoverflow.com/questions", ROUTES)
    api = [r for r in entry["routes"] if r["type"] == "api"]
    assert api and api[0]["auth"] == "none"
    assert "api.stackexchange.com" in api[0]["url"]


def test_reddit_has_no_feed_route():
    """Measured 403 across three UA strategies — must not be advertised as working."""
    _, entry = fs.resolve_routes("https://www.reddit.com/r/x/", ROUTES)
    assert all(r["type"] != "feed" for r in entry["routes"])


def test_report_names_routes_for_a_known_domain():
    out = fs.format_fallback_report(
        "https://stackoverflow.com/questions/tagged/python", ROUTES, None
    )
    assert "stackoverflow.com" in out
    assert "api.stackexchange.com" in out
    assert "archive.org/wayback" in out


def test_report_is_honest_about_an_unknown_domain():
    out = fs.format_fallback_report("https://example.invalid/x", ROUTES, [])
    assert "No curated route" in out
    assert "probe found nothing" in out


def test_report_includes_live_probe_hits():
    out = fs.format_fallback_report(
        "https://example.invalid/x", ROUTES, ["https://example.invalid/feed  (900 B)"]
    )
    assert "/feed" in out


def test_missing_routes_file_is_not_fatal():
    assert fs.load_routes(Path("/nonexistent/routes.yaml")) == {}


def test_catalog_refs_point_at_real_files():
    """A dangling api_sources/ reference sends a sub-agent to a file that isn't there."""
    for domain, entry in ROUTES["domains"].items():
        for route in entry["routes"]:
            ref = route.get("catalog")
            if ref:
                p = REPO / "references" / "api_sources" / ref
                assert p.exists(), f"{domain}: missing {p}"


# --- payload kinds --------------------------------------------------------


class FakeResp:
    def __init__(self, body, status=200, ctype=None):
        self.body = body
        self.status = status
        self.headers = {"content-type": ctype} if ctype else {}


PDF_BODY = b"%PDF-1.7\n" + b"\x00binary\xff" * 300


@pytest.mark.parametrize(
    "resp,expected",
    [
        (FakeResp(PDF_BODY), "pdf"),
        (FakeResp(b"noise", ctype="application/pdf"), "pdf"),
        (FakeResp(b'<?xml version="1.0"?><rss><channel/></rss>'), "feed"),
        (FakeResp(b'<?xml version="1.0"?><feed xmlns="..."/>'), "feed"),
        (FakeResp(b"{}", ctype="application/rss+xml"), "feed"),
        (FakeResp(b"<!DOCTYPE html><html></html>"), "html"),
        (FakeResp(b"<html><body>x</body></html>"), "html"),
        (FakeResp(b"anything", ctype="text/html; charset=utf-8"), "html"),
        (FakeResp(b'{"a":1}', ctype="application/json"), "text"),
        (FakeResp(b"\x89PNG\r\n", ctype="image/png"), "binary"),
    ],
)
def test_sniff_kind(resp, expected):
    assert fs.sniff_kind(resp) == expected


def test_pdf_does_not_reach_the_html_parser():
    """The crash this guards: lxml rejects NULL bytes and killed the whole run."""
    outcome = fs.build_outcome("http", FakeResp(PDF_BODY, ctype="application/pdf"))
    assert outcome.kind == "pdf"
    assert outcome.ok
    assert outcome.raw == PDF_BODY
    assert outcome.markdown == ""


def test_pdf_keeps_bytes_intact():
    outcome = fs.build_outcome("http", FakeResp(PDF_BODY))
    assert outcome.raw.startswith(b"%PDF-")
    assert len(outcome.raw) == len(PDF_BODY)


def test_tiny_pdf_is_thin_not_ok():
    outcome = fs.build_outcome("http", FakeResp(b"%PDF-1.7\nstub"))
    assert outcome.verdict == "thin"


def test_blocked_pdf_url_is_still_blocked():
    outcome = fs.build_outcome("http", FakeResp(PDF_BODY, status=403))
    assert outcome.verdict == "antibot"


def test_feed_is_kept_verbatim_not_markdownified():
    body = (
        b'<?xml version="1.0"?><rss><channel><title>x</title></channel></rss>'
        + b" " * 2000
    )
    outcome = fs.build_outcome("http", FakeResp(body))
    assert outcome.kind == "feed"
    assert outcome.ok
    assert outcome.raw == body
    assert outcome.markdown == ""


def test_block_page_served_as_text_is_still_caught():
    """A wall does not stop being a wall because the content-type says text."""
    body = b"Just a moment..." + b"x" * 3000
    outcome = fs.build_outcome("http", FakeResp(body, ctype="text/plain"))
    assert outcome.verdict == "antibot"


def test_size_is_comparable_across_kinds():
    html = fs.FetchOutcome("http", 200, "abc", "ok", kind="html")
    pdf = fs.FetchOutcome("http", 200, "", "ok", kind="pdf", raw=b"12345")
    assert html.size == 3 and pdf.size == 5


def test_suffix_map_covers_every_non_html_kind():
    for kind in ("pdf", "feed", "text", "binary"):
        assert kind in fs.SUFFIX_BY_KIND


def test_frontmatter_declares_non_html_kind():
    outcome = fs.FetchOutcome("http", 200, "", "ok", kind="pdf", raw=b"x" * 2000)
    robots = fs.check_robots(URL, "u", 1, robots_source(ROBOTS_OPEN))
    lines = fs.frontmatter_lines(fs.build_meta(URL, outcome, robots, [], False))
    assert "content_kind: pdf" in lines


def test_frontmatter_stays_quiet_for_html():
    outcome = fs.FetchOutcome("http", 200, GOOD, "ok", kind="html")
    robots = fs.check_robots(URL, "u", 1, robots_source(ROBOTS_OPEN))
    lines = fs.frontmatter_lines(fs.build_meta(URL, outcome, robots, [], False))
    assert "content_kind" not in lines


def test_crawl_delay_is_capped():
    """Some sites publish delays in minutes; seven probes must not stall a round."""
    assert fs.MAX_CRAWL_DELAY <= 5


def test_wikipedia_route_exists():
    _, entry = fs.resolve_routes("https://en.wikipedia.org/wiki/LLM", ROUTES)
    assert entry and entry["routes"][0]["auth"] == "none"


# --- unreachable robots.txt blocks the run, like an explicit disallow ------


def test_main_exits_3_on_unreachable_robots(monkeypatch, capsys, public_dns):
    monkeypatch.setattr(
        fs,
        "check_robots",
        lambda url, ua, timeout, _f=fs.check_robots: _f(
            url, ua, timeout, fetch=robots_source(b"", status=503)
        ),
    )
    rc = fs.main([URL])
    assert rc == 3
    assert "unreachable" in capsys.readouterr().err.lower()


def test_main_ignore_robots_overrides_unreachable(monkeypatch, public_dns):
    monkeypatch.setattr(
        fs,
        "check_robots",
        lambda url, ua, timeout, _f=fs.check_robots: _f(
            url, ua, timeout, fetch=robots_source(b"", status=503)
        ),
    )
    monkeypatch.setattr(
        fs,
        "run_ladder",
        lambda url, timeout, only: (
            fs.FetchOutcome("http", 200, GOOD, "ok"),
            [],
        ),
    )
    rc = fs.main([URL, "--ignore-robots"])
    assert rc == 0


# --- content hash + raw snapshot -------------------------------------------


def _ok_html_outcome():
    return fs.FetchOutcome(
        "http", 200, GOOD, "ok", kind="html", raw=b"<html>raw</html>"
    )


def test_build_meta_includes_content_sha256():
    import hashlib

    outcome = _ok_html_outcome()
    robots = fs.check_robots(URL, "u", 1, robots_source(ROBOTS_OPEN))
    meta = fs.build_meta(URL, outcome, robots, [], False)
    assert meta["content_sha256"] == hashlib.sha256(GOOD.encode("utf-8")).hexdigest()


def test_frontmatter_declares_content_sha256_and_snapshot_placeholder():
    outcome = _ok_html_outcome()
    robots = fs.check_robots(URL, "u", 1, robots_source(ROBOTS_OPEN))
    meta = fs.build_meta(URL, outcome, robots, [], False)
    lines = fs.frontmatter_lines(meta)
    assert f"content_sha256: {meta['content_sha256']}" in lines
    assert "snapshot: -" in lines


def test_main_without_out_reports_no_snapshot(monkeypatch, capsys, public_dns):
    monkeypatch.setattr(
        fs,
        "check_robots",
        lambda url, ua, timeout, _f=fs.check_robots: _f(
            url, ua, timeout, fetch=robots_source(ROBOTS_OPEN)
        ),
    )
    monkeypatch.setattr(
        fs,
        "run_ladder",
        lambda url, timeout, only: (
            _ok_html_outcome(),
            [],
        ),
    )
    rc = fs.main([URL])
    assert rc == 0
    assert "snapshot: -" in capsys.readouterr().err


def test_main_with_out_writes_snapshot_file(tmp_path, monkeypatch, public_dns):
    monkeypatch.setattr(
        fs,
        "check_robots",
        lambda url, ua, timeout, _f=fs.check_robots: _f(
            url, ua, timeout, fetch=robots_source(ROBOTS_OPEN)
        ),
    )
    monkeypatch.setattr(
        fs,
        "run_ladder",
        lambda url, timeout, only: (
            _ok_html_outcome(),
            [],
        ),
    )
    out = tmp_path / "source.md"
    rc = fs.main([URL, "-o", str(out)])
    assert rc == 0
    snapshot = tmp_path / "source.snapshot.html"
    assert snapshot.exists()
    assert snapshot.read_bytes() == b"<html>raw</html>"


def test_main_no_snapshot_flag_skips_the_file(tmp_path, monkeypatch, public_dns):
    monkeypatch.setattr(
        fs,
        "check_robots",
        lambda url, ua, timeout, _f=fs.check_robots: _f(
            url, ua, timeout, fetch=robots_source(ROBOTS_OPEN)
        ),
    )
    monkeypatch.setattr(
        fs,
        "run_ladder",
        lambda url, timeout, only: (
            _ok_html_outcome(),
            [],
        ),
    )
    out = tmp_path / "source.md"
    rc = fs.main([URL, "-o", str(out), "--no-snapshot"])
    assert rc == 0
    assert not (tmp_path / "source.snapshot.html").exists()
    assert not list(tmp_path.glob("*.snapshot.*"))


# --- text for the quote check ---------------------------------------------


def _minimal_pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def test_pdf_text_layer_is_saved_next_to_the_pdf(tmp_path):
    outcome = fs.FetchOutcome("http", 200, "", "ok", kind="pdf", raw=_minimal_pdf("Median migration took 14 days"))
    text_path = fs.save_text_for_quotes(tmp_path / "s01.pdf", outcome)
    assert text_path == str(tmp_path / "s01.txt")
    assert "Median migration took 14 days" in Path(text_path).read_text()


def test_unreadable_pdf_leaves_no_text(tmp_path):
    outcome = fs.FetchOutcome("http", 200, "", "ok", kind="pdf", raw=b"%PDF-1.4 garbage")
    assert fs.save_text_for_quotes(tmp_path / "s01.pdf", outcome) == "-"


def test_html_text_is_the_markdown_file_itself(tmp_path):
    outcome = fs.FetchOutcome("http", 200, GOOD, "ok")
    assert fs.save_text_for_quotes(tmp_path / "s01.md", outcome) == str(tmp_path / "s01.md")


def test_frontmatter_always_names_the_text_file():
    outcome = fs.FetchOutcome("http", 200, GOOD, "ok")
    robots = fs.check_robots(URL, "u", 1, robots_source(ROBOTS_OPEN))
    meta = fs.build_meta(URL, outcome, robots, [], False)
    assert "text: -" in fs.frontmatter_lines(meta)
    meta["text"] = "/r/.fetch/s01.md"
    assert "text: /r/.fetch/s01.md" in fs.frontmatter_lines(meta)


# --- every address contacted must be public, redirect hops included --------


@pytest.fixture
def public_dns(monkeypatch):
    monkeypatch.setattr(fs, "host_is_public", lambda url: True)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://10.0.0.5/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]:8080/",
        "file:///etc/passwd",
        "http:///no-host",
    ],
)
def test_host_is_public_refuses_local_addresses_and_other_schemes(url):
    assert not fs.host_is_public(url)


def test_host_is_public_refuses_a_name_with_any_private_record(monkeypatch):
    import socket

    records = [(0, 0, 0, "", ("93.184.215.14", 0)), (0, 0, 0, "", ("192.168.1.10", 0))]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: records)
    assert not fs.host_is_public("https://looks-public.example/")
    assert fs.public_addresses("looks-public.example", 443) == []


def test_public_addresses_lists_each_public_record_once(monkeypatch):
    import socket

    records = [(0, 0, 0, "", ("93.184.215.14", 443))] * 2 + [(0, 0, 0, "", ("2606:2800::1", 443, 0, 0))]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: records)
    assert fs.public_addresses("pub.example", 443) == ["93.184.215.14", "2606:2800::1"]


class Hop:
    def __init__(self, status, headers=None):
        self.status = status
        self.headers = headers or {}


def chain(*responses):
    sent: list[str] = []
    queue = list(responses)

    def send(url):
        sent.append(url)
        return queue.pop(0)

    return sent, send


@pytest.fixture
def internal_is_private(monkeypatch):
    monkeypatch.setattr(fs, "host_is_public", lambda url: "internal" not in url)


def test_redirect_to_a_private_address_is_refused_before_it_is_sent(internal_is_private):
    sent, send = chain(Hop(302, {"Location": "http://internal.lan/secret"}))
    with pytest.raises(fs.FetchRefused, match="internal.lan"):
        fs.follow_public_redirects("https://pub.example/a", send)
    assert sent == ["https://pub.example/a"]


def test_relative_location_is_resolved_and_followed(internal_is_private):
    sent, send = chain(Hop(301, {"LOCATION": "/b"}), Hop(200))
    resp = fs.follow_public_redirects("https://pub.example/a", send)
    assert resp.status == 200
    assert sent == ["https://pub.example/a", "https://pub.example/b"]


def test_redirect_without_location_is_returned_as_is(internal_is_private):
    sent, send = chain(Hop(302))
    assert fs.follow_public_redirects("https://pub.example/a", send).status == 302


def test_endless_redirects_stop_at_the_limit(internal_is_private):
    sent, send = chain(*[Hop(302, {"Location": "/again"})] * (fs.MAX_REDIRECTS + 2))
    with pytest.raises(fs.FetchRefused, match="redirects"):
        fs.follow_public_redirects("https://pub.example/a", send)
    assert len(sent) == fs.MAX_REDIRECTS + 1


def test_http_tier_reports_a_refusal_as_an_error(monkeypatch):
    def refuse(url, timeout, **kwargs):
        raise fs.FetchRefused(f"non-public address: {url}")

    monkeypatch.setattr(fs, "guarded_get", refuse)
    outcome = fs.tier_http("http://10.0.0.5/", 5)
    assert outcome.verdict == "error"
    assert "non-public address" in outcome.note


def test_main_refuses_a_private_start_address(monkeypatch, capsys):
    monkeypatch.setattr(
        fs, "fetch_open_copy", lambda *a: pytest.fail("looked up an open copy")
    )
    assert fs.main(["http://10.0.0.5/admin"]) == 5
    assert "non-public" in capsys.readouterr().err


class FakeRequest:
    def __init__(self, url, frame, navigation):
        self.url = url
        self.frame = frame
        self.navigation = navigation

    def is_navigation_request(self):
        return self.navigation


class FakeRoute:
    def __init__(self, url, frame="main", navigation=False):
        self.request = FakeRequest(url, frame, navigation)
        self.result = None

    def continue_(self):
        self.result = "continue"

    def abort(self, reason):
        self.result = reason


class FakeCDP:
    def __init__(self):
        self.handlers = {}
        self.sent = []

    def on(self, event, handler):
        self.handlers[event] = handler

    def send(self, method, params=None):
        self.sent.append((method, params))


class FakePage:
    def __init__(self, shared_worker="undefined"):
        self.cdp = FakeCDP()
        self.route_handler = None
        self.context = FakeContext(self.cdp)
        self.main_frame = "main"
        self.shared_worker = shared_worker

    def evaluate(self, expression):
        assert expression == "typeof SharedWorker"
        return self.shared_worker

    def route(self, pattern, handler):
        self.route_handler = handler

    def route_web_socket(self, pattern, handler):
        self.socket_handler = handler



class FakeContext:
    def __init__(self, cdp):
        self.cdp = cdp
        self.route_handler = None

    def route(self, pattern, handler):
        self.route_handler = handler

    def new_cdp_session(self, page):
        return self.cdp


def test_browser_guard_blocks_private_resources_and_redirect_hops(internal_is_private):
    page, installed = FakePage(), []
    fs.block_non_public_requests(page, installed)
    assert installed and ("Fetch.enable", {"patterns": [{"urlPattern": "*"}]}) in page.cdp.sent

    urls = ("https://pub.example/x.js", "http://internal/p.png", "data:,x", "file:///etc/hosts")
    routes = [FakeRoute(u) for u in urls]
    for route in routes:
        page.route_handler(route)
    assert [r.result for r in routes] == ["continue", "blockedbyclient", "continue", "blockedbyclient"]

    # A redirect hop reaches only the CDP handler: page.route never sees it.
    paused = page.cdp.handlers["Fetch.requestPaused"]
    paused({"requestId": "1", "request": {"url": "http://internal/secret"}})
    paused({"requestId": "2", "request": {"url": "https://pub.example/next"}})
    assert page.cdp.sent[-2:] == [
        ("Fetch.failRequest", {"requestId": "1", "errorReason": "BlockedByClient"}),
        ("Fetch.continueRequest", {"requestId": "2"}),
    ]


def test_browser_tier_refuses_a_page_loaded_without_the_guard(monkeypatch):
    import types

    launched = {}

    class Fetcher:
        @staticmethod
        def fetch(url, page_setup, **kwargs):
            launched.update(kwargs)
            try:
                page_setup(object())  # no .route: the guard fails to install
            except Exception:  # noqa: BLE001 - scrapling logs and loads anyway
                pass
            return object()

    package = types.ModuleType("scrapling")
    fetchers = types.ModuleType("scrapling.fetchers")
    fetchers.DynamicFetcher = Fetcher
    package.fetchers = fetchers
    monkeypatch.setitem(sys.modules, "scrapling", package)
    monkeypatch.setitem(sys.modules, "scrapling.fetchers", fetchers)
    outcome = fs.tier_browser("https://pub.example/", 5)
    assert (outcome.verdict, outcome.note) == ("error", "address guard was not installed")
    assert fs.NO_SHARED_WORKERS in launched["extra_flags"]
    assert launched["proxy"].startswith("http://127.0.0.1:")


def test_browser_guard_refuses_everything_while_shared_workers_exist(internal_is_private):
    page, installed = FakePage(shared_worker="function"), []
    fs.block_non_public_requests(page, installed)
    route = FakeRoute("https://pub.example/", navigation=True)
    page.route_handler(route)
    assert (installed, route.result) == ([], "blockedbyclient")


class FakeSocket:
    def __init__(self, url):
        self.url = url
        self.result = None

    def connect_to_server(self):
        self.result = "connected"

    def close(self):
        self.result = "closed"


def test_browser_guard_closes_websockets_to_private_addresses(internal_is_private):
    page = FakePage()
    fs.block_non_public_requests(page, [])
    sockets = [FakeSocket("wss://pub.example/live"), FakeSocket("ws://internal:9222/devtools")]
    for socket in sockets:
        page.socket_handler(socket)
    assert [s.result for s in sockets] == ["connected", "closed"]


def test_browser_guard_loads_no_iframe_and_no_other_page(internal_is_private):
    page = FakePage()
    fs.block_non_public_requests(page, [])
    main_nav = FakeRoute("https://pub.example/", navigation=True)
    iframe = FakeRoute("https://other.example/embed", frame="child", navigation=True)
    iframe_image = FakeRoute("https://other.example/x.png", frame="child")
    popup = FakeRoute("https://pub.example/popup", navigation=True)
    for route in (main_nav, iframe, iframe_image):
        page.route_handler(route)
    page.context.route_handler(popup)
    assert [r.result for r in (main_nav, iframe, iframe_image, popup)] == [
        "continue",
        "blockedbyclient",
        "continue",
        "blockedbyclient",
    ]


# --- the pinning proxy dials only the addresses it checked ------------------


class Upstream:
    """A local server standing in for the site; records what reaches it."""

    def __init__(self):
        import socket
        import threading

        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = self.server.getsockname()[1]
        self.received: list[bytes] = []
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            with conn:
                data = b""
                while b"\r\n\r\n" not in data:
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    data += chunk
                self.received.append(data)
                conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")


def exchange(proxy_url, payload, then=b""):
    import socket
    from urllib.parse import urlsplit

    parts = urlsplit(proxy_url)
    with socket.create_connection((parts.hostname, parts.port), timeout=5) as conn:
        conn.sendall(payload)
        reply = conn.recv(65536)
        if then and reply.startswith(b"HTTP/1.1 200"):
            conn.sendall(then)
            while chunk := conn.recv(65536):
                reply += chunk
        else:
            while chunk := conn.recv(65536):
                reply += chunk
        return reply


@pytest.fixture
def upstream(monkeypatch):
    server = Upstream()
    # WHY: "pinned.example" has no real DNS record, so reaching the server proves
    # the proxy dialled the address our resolver returned, not a fresh lookup.
    resolved = {"pinned.example": ["127.0.0.1"]}
    monkeypatch.setattr(fs, "public_addresses", lambda host, port: resolved.get(host, []))
    yield server
    server.server.close()


def test_proxy_tunnels_to_the_checked_address(upstream):
    with fs.PinningProxy(5) as proxy:
        reply = exchange(
            proxy.url,
            f"CONNECT pinned.example:{upstream.port} HTTP/1.1\r\n\r\n".encode(),
            then=b"GET /x HTTP/1.1\r\nHost: pinned.example\r\n\r\n",
        )
    assert reply.startswith(b"HTTP/1.1 200 Connection Established")
    assert reply.endswith(b"ok")
    assert upstream.received == [b"GET /x HTTP/1.1\r\nHost: pinned.example\r\n\r\n"]


def test_proxy_refuses_a_name_without_public_addresses(upstream):
    with fs.PinningProxy(5) as proxy:
        reply = exchange(proxy.url, f"CONNECT internal.lan:{upstream.port} HTTP/1.1\r\n\r\n".encode())
    assert reply.startswith(b"HTTP/1.1 403")
    assert upstream.received == []


def test_proxy_forwards_plain_http_in_origin_form(upstream):
    request = (
        f"GET http://pinned.example:{upstream.port}/a?b=1 HTTP/1.1\r\n"
        f"Host: pinned.example:{upstream.port}\r\nProxy-Connection: keep-alive\r\n\r\n"
    )
    with fs.PinningProxy(5) as proxy:
        reply = exchange(proxy.url, request.encode())
    assert reply.endswith(b"ok")
    assert upstream.received == [
        f"GET /a?b=1 HTTP/1.1\r\nHost: pinned.example:{upstream.port}\r\nConnection: close\r\n\r\n".encode()
    ]


@pytest.mark.parametrize(
    "request_line",
    ["GET https://pinned.example/ HTTP/1.1", "CONNECT pinned.example HTTP/1.1", "GET /relative HTTP/1.1"],
)
def test_proxy_refuses_requests_it_cannot_pin(upstream, request_line):
    with fs.PinningProxy(5) as proxy:
        reply = exchange(proxy.url, f"{request_line}\r\n\r\n".encode())
    assert reply.startswith(b"HTTP/1.1 403")
    assert upstream.received == []


def fake_fetcher_session(monkeypatch, calls):
    import types

    class Session:
        def __enter__(self):
            self._curl_session = types.SimpleNamespace(trust_env=True)
            calls.append(self._curl_session)
            return self

        def __exit__(self, *exc):
            return False

        def get(self, url, **kwargs):
            calls.append(kwargs)
            return Hop(200)

    package = types.ModuleType("scrapling")
    fetchers = types.ModuleType("scrapling.fetchers")
    fetchers.FetcherSession = Session
    package.fetchers = fetchers
    monkeypatch.setitem(sys.modules, "scrapling", package)
    monkeypatch.setitem(sys.modules, "scrapling.fetchers", fetchers)


@pytest.mark.parametrize(
    ("environment", "expected"),
    [
        ({}, "pinning"),
        ({"no": "pub.example"}, "pinning"),
        ({"http": "http://corp:3128"}, "pinning"),
        ({"https": "http://corp:3128", "no": "pub.example"}, "http://corp:3128"),
        ({"all": "socks5://corp:1080"}, "socks5://corp:1080"),
    ],
)
def test_http_tier_names_its_proxy_on_every_request(monkeypatch, public_dns, environment, expected):
    import urllib.request

    calls: list = []
    fake_fetcher_session(monkeypatch, calls)
    monkeypatch.setattr(urllib.request, "getproxies_environment", lambda: environment)
    fs.guarded_get("https://pub.example/", 5)
    curl_session, request = calls
    assert curl_session.trust_env is False
    proxy = request["proxy"]
    assert proxy.startswith("http://127.0.0.1:") if expected == "pinning" else proxy == expected
