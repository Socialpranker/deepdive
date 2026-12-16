"""Tests for scripts/oa_resolve.py and the open-copy step of fetch_source.main."""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import fetch_source as fs  # noqa: E402
import oa_resolve as oa  # noqa: E402

OA_WORK = {
    "ids": {"pmcid": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6711264"},
    "open_access": {"is_oa": True, "oa_url": "https://journals.org/a.pdf"},
    "best_oa_location": {"pdf_url": "https://journals.org/a.pdf", "landing_page_url": "https://journals.org/a"},
}
CLOSED_WORK = {"ids": {}, "open_access": {"is_oa": False, "oa_url": None}, "best_oa_location": None}


def no_network(url):
    raise AssertionError(f"unexpected lookup: {url}")


def urls(cands):
    return [c.url for c in cands]


def test_openalex_urls_that_would_break_frontmatter_are_dropped():
    work = {
        "ids": {"pmcid": "PMC12\nx: y"},
        "open_access": {"is_oa": True, "oa_url": "javascript:alert(1)"},
        "best_oa_location": {"pdf_url": "https://a.org/x.pdf\nfetch_tier: browser", "landing_page_url": "https://a.org/ok"},
    }
    assert oa.openalex_copies(work) == ["https://a.org/ok"]


def test_github_blob_goes_to_raw():
    c = oa.open_copies_to_try_first("https://github.com/o/r/blob/main/docs/a.md", no_network)
    assert c == [oa.Candidate("https://raw.githubusercontent.com/o/r/main/docs/a.md", "github-raw")]


def test_arxiv_abs_goes_to_pdf_without_version_pin():
    c = oa.open_copies_to_try_first("https://arxiv.org/abs/2401.01234v2", no_network)
    assert urls(c) == ["https://arxiv.org/pdf/2401.01234"]


def test_discourse_topic_goes_to_raw():
    c = oa.open_copies_to_try_first("https://devforum.roblox.com/t/some-title/2318921/5", no_network)
    assert urls(c) == ["https://devforum.roblox.com/raw/2318921"]


def test_doi_is_looked_up_in_openalex_and_pmc_comes_first():
    asked = []

    def fetch(url):
        asked.append(url)
        return OA_WORK

    c = oa.open_copies_to_try_first("https://doi.org/10.1371/journal.pone.0000308", fetch)
    assert asked == ["https://api.openalex.org/works/doi:10.1371/journal.pone.0000308"]
    assert urls(c) == [
        "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6711264/fullTextXML",
        "https://journals.org/a.pdf",
        "https://journals.org/a",
    ]


def test_doi_inside_a_publisher_url_is_found():
    assert oa.find_doi("https://link.springer.com/article/10.1007/s10664-021-09999-1") == "10.1007/s10664-021-09999-1"
    assert oa.find_doi("https://example.com/blog/post") is None


def test_closed_paper_gives_no_candidates():
    assert oa.open_copies_to_try_first("https://doi.org/10.1000/xyz", lambda u: CLOSED_WORK) == []


def test_failed_lookup_gives_no_candidates():
    assert oa.open_copies_to_try_first("https://doi.org/10.1000/xyz", lambda u: None) == []


def test_pubmed_id_is_looked_up_by_pmid():
    asked = []
    oa.open_copies_to_try_first("https://pubmed.ncbi.nlm.nih.gov/31452104/", lambda u: asked.append(u))
    assert asked == ["https://api.openalex.org/works/pmid:31452104"]


def test_plain_page_has_no_candidates():
    assert oa.open_copies_to_try_first("https://example.com/section/technology", no_network) == []


# --- fetch_source: the first open copy that loads wins --------------------

GOOD = "x" * (fs.MIN_CONTENT_CHARS + 1)
OPEN_ROBOTS = {"allowed": True, "ai_disallowed": [], "robots_url": "-"}


def test_open_copy_wins_and_is_recorded(monkeypatch, tmp_path, capsys):
    cands = [oa.Candidate("https://a.org/closed.pdf", "openalex-oa"), oa.Candidate("https://b.org/open.pdf", "openalex-oa")]
    monkeypatch.setattr(oa, "open_copies_to_try_first", lambda url: cands)
    monkeypatch.setattr(fs, "host_is_public", lambda url: True)
    monkeypatch.setattr(fs, "check_robots", lambda url, ua, t: OPEN_ROBOTS)
    verdicts = {"https://a.org/closed.pdf": "auth-wall", "https://b.org/open.pdf": "ok"}
    monkeypatch.setattr(fs, "run_ladder", lambda url, t, only: (fs.FetchOutcome("http", 200, GOOD, verdicts[url]), []))
    meta_path = tmp_path / "m.json"
    rc = fs.main(["https://doi.org/10.1/x", "-o", str(tmp_path / "s.md"), "--meta", str(meta_path)])
    assert rc == 0
    import json

    meta = json.loads(meta_path.read_text())
    assert meta["url"] == "https://b.org/open.pdf"
    assert meta["resolved_from"] == "https://doi.org/10.1/x"
    assert [t["result"] for t in meta["open_copies_tried"]] == ["auth-wall", "ok"]
    assert "fetch_note: open copy via openalex-oa: https://b.org/open.pdf" in capsys.readouterr().err


def test_private_address_copy_is_never_fetched(monkeypatch):
    cands = [oa.Candidate("http://10.0.0.5/a.pdf", "openalex-oa")]
    tried = []

    def ladder(url, t, only):
        raise AssertionError("fetched a private address")

    monkeypatch.setattr(fs, "run_ladder", ladder)
    assert fs.fetch_open_copy("https://doi.org/10.1/x", "u", 5, None, tried, lookup=lambda u: cands) is None
    assert tried[0]["result"] == "non-public address"


def test_robots_disallowed_copy_is_skipped(monkeypatch):
    cands = [oa.Candidate("https://a.org/x.pdf", "openalex-oa")]
    monkeypatch.setattr(fs, "host_is_public", lambda url: True)
    monkeypatch.setattr(fs, "check_robots", lambda url, ua, t: {**OPEN_ROBOTS, "allowed": False})
    tried = []
    assert fs.fetch_open_copy("https://doi.org/10.1/x", "u", 5, None, tried, lookup=lambda u: cands) is None
    assert tried[0]["result"] == "robots-disallowed"
