"""Open copies of a URL that fetch_source.py tries before the URL itself.

On 59 past runs (16.12.2026) 12% of sources were read partly or not at all, and
the top domains were doi.org, github.com, a Discourse forum, PubMed, Springer and
arXiv. Each of those has an open door the HTML page does not show: a legal open
access copy of a paper (OpenAlex finds it from a DOI or a PubMed id), the raw file
behind a GitHub page, the plain text of a Discourse topic, the PDF of an arXiv
preprint. Taking that door is a lookup, so a script does it, not the model.

No email or other identity goes into these requests: OpenAlex and Europe PMC do
not require one, and the user's address is private.
"""

from __future__ import annotations

import json
import re
import urllib.request
from typing import Callable, NamedTuple
from urllib.parse import quote, urlsplit

FetchJson = Callable[[str], dict | None]

DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s?#&\"'<>]+)", re.IGNORECASE)
PMID_RE = re.compile(r"^/(\d{5,9})/?$")
ARXIV_ABS_RE = re.compile(r"^/(?:abs|html)/([\w.\-/]+?)(?:v\d+)?/?$")
GITHUB_BLOB_RE = re.compile(r"^/([^/]+)/([^/]+)/blob/(.+)$")
DISCOURSE_TOPIC_RE = re.compile(r"^/t/(?:[^/]+/)?(\d+)(?:/\d+)?/?$")

PMCID_RE = re.compile(r"^PMC\d+$")
# WHY: OpenAlex data is third-party input; a URL with whitespace or a control
# character would break the one-value-per-line frontmatter it is written into.
SAFE_URL_RE = re.compile(r"^https?://[^\s\x00-\x1f\x7f]+$")

OPENALEX = "https://api.openalex.org/works/"
EUROPEPMC_FULLTEXT = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"


def default_fetch_json(url: str, timeout: int = 20) -> dict | None:
    req = urllib.request.Request(url, headers={"User-Agent": "deepdive-fetch", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        # WHY: a lookup that fails only removes one candidate; the original URL
        # is still fetched, so the error is not worth stopping the run for.
        return None


def find_doi(url: str) -> str | None:
    parts = urlsplit(url)
    path = parts.path
    if parts.netloc.lower().endswith("doi.org"):
        path = path.lstrip("/")
    m = DOI_RE.search(path)
    if not m:
        return None
    return m.group(1).rstrip(".,;)").removesuffix(".pdf").removesuffix("/full").removesuffix("/abstract")


def openalex_copies(work: dict | None) -> list[str]:
    if not work:
        return []
    out: list[str] = []
    pmcid = str((work.get("ids") or {}).get("pmcid") or "").rstrip("/").rsplit("/", 1)[-1].upper()
    if PMCID_RE.match(pmcid):
        out.append(EUROPEPMC_FULLTEXT.format(pmcid=pmcid))
    if (work.get("open_access") or {}).get("is_oa"):
        best = work.get("best_oa_location") or {}
        for u in (best.get("pdf_url"), best.get("landing_page_url"), work["open_access"].get("oa_url")):
            if isinstance(u, str) and SAFE_URL_RE.match(u) and u not in out:
                out.append(u)
    return out


class Candidate(NamedTuple):
    url: str
    route: str


def open_copies_to_try_first(url: str, fetch_json: FetchJson = default_fetch_json) -> list[Candidate]:
    parts = urlsplit(url)
    host = parts.netloc.lower().removeprefix("www.")
    path = parts.path

    if host == "github.com" and (m := GITHUB_BLOB_RE.match(path)):
        owner, repo, rest = m.groups()
        return [Candidate(f"https://raw.githubusercontent.com/{owner}/{repo}/{rest}", "github-raw")]

    if host in ("arxiv.org", "export.arxiv.org") and (m := ARXIV_ABS_RE.match(path)):
        return [Candidate(f"https://arxiv.org/pdf/{m.group(1)}", "arxiv-pdf")]

    if host in ("pubmed.ncbi.nlm.nih.gov",) and (m := PMID_RE.match(path)):
        work = fetch_json(OPENALEX + "pmid:" + m.group(1))
        return [Candidate(u, "openalex-oa") for u in openalex_copies(work)]

    if doi := find_doi(url):
        work = fetch_json(OPENALEX + "doi:" + quote(doi, safe="/"))
        return [Candidate(u, "openalex-oa") for u in openalex_copies(work) if u != url]

    if m := DISCOURSE_TOPIC_RE.match(path):
        # WHY: Discourse serves /raw/<topic id> as plain text even where the topic
        # page needs JavaScript; on a site that is not Discourse it is a 404 and the
        # original URL is fetched next, so guessing costs one request.
        return [Candidate(f"{parts.scheme}://{parts.netloc}/raw/{m.group(1)}", "discourse-raw")]

    return []
