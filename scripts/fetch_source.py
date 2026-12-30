#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "scrapling[fetchers]>=0.4.14,<0.5",
#   "markdownify>=0.13",
#   "protego>=0.5",
#   "pyyaml>=6.0",
#   "tld>=0.13",
#   "pypdf>=7.2.0",
# ]
# ///
"""Escalating fetcher for Phase 4, used only when WebFetch cannot reach a source.

WebFetch honours robots.txt AI-agent directives, so a growing share of otherwise
public pages come back as "unable to fetch" rather than as content. This script is
the sanctioned second attempt: it fetches with a real browser stack and reports
exactly which tier succeeded, so the provenance lands in the source frontmatter
instead of being silently laundered.

Tiers (tried in order, stops at the first that yields real content):
    http     Fetcher.get with Chrome TLS/header impersonation
    browser  DynamicFetcher — real headless Chromium, runs the page's JS

Every address either tier contacts, redirect hops and page resources included,
must resolve to public IPs only; anything else is refused before the request.
Both tiers connect through a local proxy that resolves each name once and dials
exactly the addresses it checked, so a name cannot answer differently later.

Deliberately NOT implemented — these are out of scope, not "not yet":
    * Cloudflare / CAPTCHA challenge solving (StealthyFetcher solve_cloudflare)
    * cookies, credentials, or auth headers of any kind
    * paywall or login-wall circumvention

An auth wall or an anti-bot challenge is a terminal result here. The caller falls
back to the existing protocol in channels.md (preprint -> archive -> author copy ->
alternative source) or to a documented endpoint in api_sources/ — a site that
blocks bots almost always has an API that does not.

Content is always extracted with main_content_only=True, which runs scrapling's
prompt-injection sanitiser (drops CSS-hidden and aria-hidden nodes, <template>,
HTML comments, zero-width characters). Fetched pages are untrusted input; a
sub-agent reads this output, so the sanitiser is mandatory, not cosmetic.

Exit codes: 0 ok · 3 robots-disallowed · 4 blocked (auth wall / anti-bot) · 5 error
"""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import select
import socket
import sys
import threading
import urllib.request
from datetime import date, timezone, datetime
from pathlib import Path
from typing import NamedTuple
from urllib.parse import urljoin, urlparse, urlsplit, urlunparse, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oa_resolve  # noqa: E402


def _pin_system_dns() -> None:
    # curl_cffi resolves through c-ares, which reads only /etc/resolv.conf. On macOS
    # with DNS set by a VPN or profile that file has no nameserver, and every
    # request dies with "Could not contact DNS servers" while system curl works.
    # Hand c-ares the resolvers macOS actually uses, so no third-party DNS is added.
    if sys.platform != "darwin":
        return
    try:
        if "nameserver" in Path("/etc/resolv.conf").read_text():
            return
    except OSError:
        pass
    import re
    import subprocess

    try:
        out = subprocess.run(
            ["scutil", "--dns"], capture_output=True, text=True, timeout=5
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return
    servers = sorted(set(re.findall(r"nameserver\[\d+\]\s*:\s*(\S+)", out)))
    if not servers:
        return
    from curl_cffi import CurlOpt
    from curl_cffi import requests as curl_requests

    pinned = ",".join(servers).encode()
    orig_init = curl_requests.Session.__init__

    def init(self, *args, **kwargs):
        opts = dict(kwargs.pop("curl_options", None) or {})
        opts.setdefault(CurlOpt.DNS_SERVERS, pinned)
        orig_init(self, *args, curl_options=opts, **kwargs)

    curl_requests.Session.__init__ = init

DEFAULT_UA_TOKEN = "deepdive-research"

# Tokens the major AI crawlers answer to. We never send these as our UA; we read
# their robots.txt verdict so the operator sees what the site actually asked for.
AI_CRAWLER_TOKENS = (
    "GPTBot",
    "ClaudeBot",
    "anthropic-ai",
    "CCBot",
    "Google-Extended",
    "PerplexityBot",
    "Bytespider",
)

# A page that returns 200 but is really a wall. Matched against the first 2 KB of
# extracted text, case-insensitively.
BLOCK_MARKERS = (
    "enable js and disable any ad blocker",
    "please enable javascript",
    "you've been blocked by network security",
    "verify you are human",
    "checking your browser before accessing",
    "just a moment...",
    "attention required!",
    "access denied",
    "request unsuccessful",
    "are you a robot",
)

PAYWALL_MARKERS = (
    "subscribe to continue",
    "subscribers only",
    "create a free account to continue",
    "log in to your",
    "sign in to read",
    "this article is for subscribers",
    "developer token",
)

# Below this, "content" is a stub even if the status was 200.
MIN_CONTENT_CHARS = 500


class FetchOutcome:
    """Result of one tier attempt, or of the whole ladder."""

    def __init__(
        self,
        tier: str,
        status: int | None,
        markdown: str,
        verdict: str,
        note: str = "",
        kind: str = "html",
        raw: bytes | None = None,
    ) -> None:
        self.tier = tier
        self.status = status
        self.markdown = markdown
        self.verdict = verdict  # ok | antibot | auth-wall | thin | error
        self.note = note
        self.kind = kind  # html | pdf | feed | text | binary
        self.raw = raw  # populated for every kind except html

    @property
    def ok(self) -> bool:
        return self.verdict == "ok"

    @property
    def size(self) -> int:
        """Comparable payload size regardless of kind — used to rank failures."""
        return len(self.markdown) if self.kind == "html" else len(self.raw or b"")


def _robots_url(url: str) -> str:
    parts = urlparse(url)
    return urlunparse((parts.scheme, parts.netloc, "/robots.txt", "", "", ""))


def decode_robots(body) -> str:
    """Decode a robots.txt body to text.

    scrapling hands back `bytes`. Passing those through str() yields the literal
    "b'User-agent: ...'" repr, which Protego parses as a single junk line and then
    reports zero rules — i.e. "everything is allowed". The failure is silent and
    fail-open, so it stays a named function with a test rather than an inline cast.
    """
    if isinstance(body, bytes):
        return body.decode("utf-8", errors="replace")
    return str(body)


MAX_REDIRECTS = 10
REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})


class FetchRefused(Exception):
    pass


def public_addresses(host: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return []
    addresses = list(dict.fromkeys(i[4][0].split("%")[0] for i in infos))
    if not addresses or not all(ipaddress.ip_address(a).is_global for a in addresses):
        return []
    return addresses


def host_is_public(url: str) -> bool:
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError:
        return False
    return bool(public_addresses(parts.hostname, port))


PROXY_REFUSED = b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
PROXY_UNREACHABLE = b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
HOP_BY_HOP = frozenset({b"connection", b"keep-alive", b"proxy-connection", b"proxy-authorization"})
MAX_REQUEST_HEAD = 64 * 1024


class PinningProxy:
    """Local HTTP proxy that dials only the public addresses it resolved itself.

    WHY: checking a name and then letting curl or Chromium look it up again
    leaves a gap: a DNS server can answer a public address to the check and
    127.0.0.1 to the connection (DNS rebinding). Behind this proxy the client
    never resolves the target, and the proxy connects to the very addresses it
    checked. curl's CURLOPT_RESOLVE was rejected: when its entry does not match
    the name curl looks up (IDN, a trailing dot), curl silently resolves anew.
    """

    def __init__(self, timeout: int):
        self.timeout = timeout
        self._server = socket.create_server(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{self._server.getsockname()[1]}"
        threading.Thread(target=self._serve, daemon=True).start()

    def __enter__(self) -> PinningProxy:
        return self

    def __exit__(self, *exc) -> None:
        self._server.close()

    def _serve(self) -> None:
        while True:
            try:
                client, _ = self._server.accept()
            except OSError:
                return
            threading.Thread(target=self._handle, args=(client,), daemon=True).start()

    def _handle(self, client: socket.socket) -> None:
        with client:
            client.settimeout(self.timeout)
            try:
                head, rest = _read_request_head(client)
                lines = head.split(b"\r\n")
                method, target, version = lines[0].decode("latin-1").split(" ", 2)
                tunnel = method == "CONNECT"
                parts = urlsplit(("//" + target) if tunnel else target)
                default_port = None if tunnel else 80
                port = parts.port or default_port
            except (OSError, ValueError):
                return
            if not parts.hostname or not port or (not tunnel and parts.scheme != "http"):
                client.sendall(PROXY_REFUSED)
                return
            addresses = public_addresses(parts.hostname, port)
            if not addresses:
                client.sendall(PROXY_REFUSED)
                return
            upstream = _dial(addresses, port, self.timeout)
            if upstream is None:
                client.sendall(PROXY_UNREACHABLE)
                return
            with upstream:
                if tunnel:
                    client.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                    first = rest
                else:
                    path = urlunsplit(("", "", parts.path or "/", parts.query, ""))
                    kept = [
                        line
                        for line in lines[1:]
                        if line and line.split(b":", 1)[0].strip().lower() not in HOP_BY_HOP
                    ]
                    first = (
                        f"{method} {path} {version}\r\n".encode("latin-1")
                        + b"\r\n".join([*kept, b"Connection: close"])
                        + b"\r\n\r\n"
                        + rest
                    )
                try:
                    if first:
                        upstream.sendall(first)
                    _pipe(client, upstream, self.timeout)
                except OSError:
                    return


def _read_request_head(client: socket.socket) -> tuple[bytes, bytes]:
    buf = b""
    while b"\r\n\r\n" not in buf:
        if len(buf) > MAX_REQUEST_HEAD:
            raise ValueError("request head too large")
        chunk = client.recv(65536)
        if not chunk:
            raise ValueError("connection closed before the request head")
        buf += chunk
    head, _, rest = buf.partition(b"\r\n\r\n")
    return head, rest


def _dial(addresses: list[str], port: int, timeout: int) -> socket.socket | None:
    for address in addresses:
        try:
            return socket.create_connection((address, port), timeout=timeout)
        except OSError:
            continue
    return None


def _pipe(a: socket.socket, b: socket.socket, timeout: int) -> None:
    while True:
        readable, _, _ = select.select([a, b], [], [], timeout)
        if not readable:
            return
        for sock in readable:
            data = sock.recv(65536)
            if not data:
                return
            (b if sock is a else a).sendall(data)


def _header(resp, name: str) -> str:
    for key, value in dict(getattr(resp, "headers", None) or {}).items():
        if str(key).lower() == name:
            return str(value)
    return ""


def follow_public_redirects(url: str, send):
    # WHY: a page from a web search or an OpenAlex record can redirect to
    # 127.0.0.1 or a LAN address, and whatever answers there would be saved as a
    # source. curl's own CurlFollow.SAFE checks the IP it connected to, which is
    # the proxy's when one is set (VPN, corporate, an agent sandbox), so it rejects
    # every redirect there; checking each hop here works with and without a proxy.
    for _ in range(MAX_REDIRECTS + 1):
        if not host_is_public(url):
            raise FetchRefused(f"non-public address: {url}")
        resp = send(url)
        location = _header(resp, "location")
        if resp.status not in REDIRECT_STATUSES or not location:
            return resp
        url = urljoin(url, location)
    raise FetchRefused(f"more than {MAX_REDIRECTS} redirects")


def guarded_get(url: str, timeout: int, **kwargs):
    from scrapling.fetchers import FetcherSession

    env_proxies = urllib.request.getproxies_environment()

    # WHY: one session for the whole chain keeps cookies a site sets on a
    # redirect hop, as curl did when it followed redirects itself.
    with FetcherSession() as session, PinningProxy(timeout) as pinning:
        # WHY: with trust_env on, libcurl reads no_proxy itself even when a
        # proxy is passed, and sends a matching name straight out with its own
        # DNS lookup. Off, curl_cffi empties NOPROXY and every hop goes through
        # the proxy named below. scrapling exposes its curl session only as
        # this private attribute; if it is renamed, the tier fails loudly.
        session._curl_session.trust_env = False

        def send(hop: str):
            # WHY: a proxy from the environment (an agent sandbox, a VPN) stays
            # in use and resolves names itself, so there pinning is impossible;
            # deepdive-fetch runs with a clean environment, where it applies.
            scheme = urlsplit(hop).scheme
            proxy = env_proxies.get(scheme) or env_proxies.get("all") or pinning.url
            return session.get(
                hop, timeout=timeout, follow_redirects=False, proxy=proxy, **kwargs
            )

        return follow_public_redirects(url, send)


NO_SHARED_WORKERS = "--disable-blink-features=SharedWorker"


def block_non_public_requests(page, installed: list) -> None:
    # WHY: a shared worker runs outside the page, where neither route nor the
    # page's CDP session sees its requests: it reached localhost past the whole
    # guard. scrapling loads the page even when page_setup fails, so a browser
    # that still has SharedWorker gets every request refused instead.
    if page.evaluate("typeof SharedWorker") != "undefined":
        page.route("**/*", lambda route: route.abort("blockedbyclient"))
        return
    verdicts: dict[str, bool] = {}

    def allowed(url: str) -> bool:
        parts = urlsplit(url)
        if parts.scheme in ("data", "blob", "about"):
            return True
        if parts.scheme not in ("http", "https", "ws", "wss"):
            return False
        host = parts.hostname or ""
        if host not in verdicts:
            verdicts[host] = host_is_public(f"http://{parts.netloc}/")
        return verdicts[host]

    def handle_route(route):
        request = route.request
        if request.is_navigation_request() and request.frame != page.main_frame:
            return route.abort("blockedbyclient")
        if allowed(request.url):
            return route.continue_()
        return route.abort("blockedbyclient")

    def handle_socket(socket):
        if allowed(socket.url):
            return socket.connect_to_server()
        return socket.close()

    def handle_paused(event):
        if allowed(event["request"]["url"]):
            return cdp.send("Fetch.continueRequest", {"requestId": event["requestId"]})
        return cdp.send(
            "Fetch.failRequest",
            {"requestId": event["requestId"], "errorReason": "BlockedByClient"},
        )

    # WHY: page.route never sees a redirect hop (a page that answers 302 to
    # localhost loaded with it alone), while CDP Fetch pauses every hop, and
    # neither sees a WebSocket, hence route_web_socket. CDP Fetch covers only the
    # page's own process: a cross-site iframe runs in another one under site
    # isolation, and its requests followed redirects to localhost unchecked. So
    # no iframe or popup loads at all; their content is never saved anyway.
    # context.route also refuses a service worker's script, which the page
    # itself does not request, so no service worker ever starts.
    page.route("**/*", handle_route)
    page.context.route("**/*", lambda route: route.abort("blockedbyclient"))
    page.route_web_socket("**/*", handle_socket)
    cdp = page.context.new_cdp_session(page)
    cdp.on("Fetch.requestPaused", handle_paused)
    cdp.send("Fetch.enable", {"patterns": [{"urlPattern": "*"}]})
    installed.append(True)


def _default_robots_fetch(robots_url: str, timeout: int):
    resp = guarded_get(robots_url, timeout, stealthy_headers=True)
    return resp.status, resp.body


def check_robots(url: str, ua_token: str, timeout: int, fetch=None) -> dict:
    """Return the robots.txt verdict for our UA and, separately, for AI crawlers.

    Two verdicts because they are two different questions. `allowed` is whether a
    generic client may fetch this path — that is the rule we honour by default.
    `ai_disallowed` records whether the site specifically excluded AI crawlers,
    which is information the operator is entitled to see before overriding.

    `fetch` is injectable so the parsing path can be tested against a robots.txt
    that is known to be restrictive.
    """
    from protego import Protego

    fetch = fetch or _default_robots_fetch
    verdict = {
        "robots_url": _robots_url(url),
        "allowed": True,
        "ai_disallowed": [],
        "crawl_delay": None,
        "fetched": False,
        "unreachable": False,
        "error": "",
    }
    try:
        status, body = fetch(verdict["robots_url"], timeout)
        if status in (404, 410):
            # RFC 9309 §2.3.1.3: no robots.txt means no restriction was expressed.
            verdict["error"] = f"robots.txt status {status}"
            return verdict
        if status != 200 or body is None:
            # RFC 9309 §2.3.1.4: unreachable (5xx, junk status) means fail closed —
            # this is "we could not find out", not "nothing was expressed".
            verdict["error"] = f"robots.txt status {status}"
            verdict["unreachable"] = True
            verdict["allowed"] = False
            return verdict
        if not body:
            verdict["fetched"] = True
            return verdict
        parser = Protego.parse(decode_robots(body))
        verdict["fetched"] = True
        verdict["allowed"] = bool(parser.can_fetch(url, ua_token))
        verdict["crawl_delay"] = parser.crawl_delay(ua_token)
        verdict["ai_disallowed"] = [
            token for token in AI_CRAWLER_TOKENS if not parser.can_fetch(url, token)
        ]
    except Exception as exc:  # noqa: BLE001 - robots failure must not abort the fetch
        # Network error / timeout: also unreachable, also fail closed.
        verdict["error"] = f"{type(exc).__name__}: {exc}"
        verdict["unreachable"] = True
        verdict["allowed"] = False
    return verdict


def sniff_kind(resp) -> str:
    """Classify the payload before anything tries to parse it as a document.

    Feeding a PDF to the HTML parser is not a slow path, it is a crash: lxml
    rejects the NULL bytes with "All strings must be XML compatible" and the whole
    run dies on what is a perfectly good source. Academic channels are mostly PDFs,
    so this check guards the most valuable source type in the skill.

    Feeds are separated for a different reason: markdownifying XML destroys the
    structure that makes a feed worth fetching. The fallback routes point at feeds,
    so this path gets used.
    """
    body = resp.body or b""
    ctype = ""
    headers = getattr(resp, "headers", None)
    if headers:
        try:
            ctype = str(headers.get("content-type") or "").lower()
        except Exception:  # noqa: BLE001 - header access varies by fetcher
            ctype = ""

    if body[:5] == b"%PDF-" or "application/pdf" in ctype:
        return "pdf"

    head = body[:512].lstrip().lower()
    if (
        any(m in head for m in (b"<rss", b"<feed", b"<rdf:rdf"))
        or "rss+xml" in ctype
        or "atom+xml" in ctype
    ):
        return "feed"
    if "html" in ctype or head[:9] == b"<!doctype" or head[:5] == b"<html":
        return "html"
    if "json" in ctype or "xml" in ctype or ctype.startswith("text/"):
        return "text"
    if not ctype and b"<" in head:
        return "html"
    return "binary"


def _to_markdown(page) -> str:
    """Extract main content as markdown, with the prompt-injection sanitiser on."""
    from scrapling.core.shell import Convertor

    chunks = list(
        Convertor._extract_content(
            page,
            extraction_type="markdown",
            css_selector=None,
            main_content_only=True,
        )
    )
    return "\n\n".join(c for c in chunks if c).strip()


MIN_BINARY_BYTES = 1024

# Some sites publish a Crawl-delay measured in minutes. We make at most seven
# probe requests, so cap it rather than stall a research round.
MAX_CRAWL_DELAY = 2.0

SUFFIX_BY_KIND = {"pdf": ".pdf", "feed": ".xml", "text": ".txt", "binary": ".bin"}


def classify_binary(status: int | None, size: int, kind: str) -> tuple[str, str]:
    """Status-only verdict for payloads there is no point reading as text."""
    if status in (401, 402, 407):
        return "auth-wall", f"HTTP {status}"
    if status == 403:
        return "antibot", "HTTP 403"
    if status is None or status >= 400:
        return "error", f"HTTP {status}"
    if size < MIN_BINARY_BYTES:
        return "thin", f"{size} B below {MIN_BINARY_BYTES} threshold for {kind}"
    return "ok", ""


def classify(status: int | None, markdown: str) -> tuple[str, str]:
    """Map (status, content) onto a verdict. Never trust the status alone.

    scrapling returns a populated response object and a zero exit code for a 401
    or a 403 challenge page, so a caller that only checks "did it write a file"
    records a block page as a source.
    """
    head = markdown[:2000].lower()

    for marker in BLOCK_MARKERS:
        if marker in head:
            return "antibot", f"block page matched {marker!r}"
    for marker in PAYWALL_MARKERS:
        if marker in head:
            return "auth-wall", f"paywall page matched {marker!r}"

    if status in (401, 402, 407):
        return "auth-wall", f"HTTP {status}"
    if status == 403:
        return "antibot", "HTTP 403"
    if status == 429:
        return "error", "HTTP 429 rate limited"
    if status is None or status >= 500:
        return "error", f"HTTP {status}"
    if status >= 400:
        return "error", f"HTTP {status}"

    if len(markdown) < MIN_CONTENT_CHARS:
        return "thin", f"{len(markdown)} chars below {MIN_CONTENT_CHARS} threshold"

    return "ok", ""


def build_outcome(tier: str, resp) -> FetchOutcome:
    """Turn a fetcher response into an outcome, routed by payload kind."""
    kind = sniff_kind(resp)
    raw = resp.body or b""

    if kind == "html":
        try:
            markdown = _to_markdown(resp)
        except Exception as exc:  # noqa: BLE001 - a mis-sniffed payload must not crash
            return FetchOutcome(
                tier,
                resp.status,
                "",
                "error",
                f"parse failed: {type(exc).__name__}",
                kind="binary",
                raw=raw,
            )
        verdict, note = classify(resp.status, markdown)
        return FetchOutcome(
            tier, resp.status, markdown, verdict, note, kind="html", raw=raw
        )

    if kind in ("feed", "text"):
        # Kept verbatim: markdownifying XML/JSON destroys the structure that is the
        # whole reason for fetching it. Still classified on the decoded text so a
        # block page served as text/plain does not sail through.
        text = raw.decode("utf-8", errors="replace")
        verdict, note = classify(resp.status, text)
        if verdict == "thin" and len(raw) >= MIN_BINARY_BYTES:
            verdict, note = "ok", ""
        return FetchOutcome(tier, resp.status, "", verdict, note, kind=kind, raw=raw)

    verdict, note = classify_binary(resp.status, len(raw), kind)
    return FetchOutcome(tier, resp.status, "", verdict, note, kind=kind, raw=raw)


def tier_http(url: str, timeout: int) -> FetchOutcome:
    try:
        resp = guarded_get(url, timeout, impersonate="chrome", stealthy_headers=True)
    except Exception as exc:  # noqa: BLE001
        return FetchOutcome("http", None, "", "error", f"{type(exc).__name__}: {exc}")
    return build_outcome("http", resp)


def tier_browser(url: str, timeout: int) -> FetchOutcome:
    from scrapling.fetchers import DynamicFetcher

    installed: list = []
    try:
        with PinningProxy(timeout) as proxy:
            resp = DynamicFetcher.fetch(
                url,
                headless=True,
                network_idle=True,
                timeout=timeout * 1000,
                disable_resources=False,
                page_setup=lambda page: block_non_public_requests(page, installed),
                extra_flags=[NO_SHARED_WORKERS],
                proxy=proxy.url,
            )
    except Exception as exc:  # noqa: BLE001
        return FetchOutcome(
            "browser", None, "", "error", f"{type(exc).__name__}: {exc}"
        )
    # WHY: scrapling logs a failing page_setup and loads the page anyway, which
    # would be a page fetched with no address check at all.
    if not installed:
        return FetchOutcome("browser", None, "", "error", "address guard was not installed")
    return build_outcome("browser", resp)


TIERS = {"http": tier_http, "browser": tier_browser}


def run_ladder(
    url: str, timeout: int, only: str | None
) -> tuple[FetchOutcome, list[dict]]:
    """Walk the tiers until one returns real content. Return (best, trail)."""
    order = [only] if only else ["http", "browser"]
    trail: list[dict] = []
    best: FetchOutcome | None = None

    for name in order:
        outcome = TIERS[name](url, timeout)
        trail.append(
            {
                "tier": name,
                "status": outcome.status,
                "verdict": outcome.verdict,
                "chars": outcome.size,
                "kind": outcome.kind,
                "note": outcome.note,
            }
        )
        if outcome.ok:
            return outcome, trail
        # Keep the most informative failure: real content beats an empty error.
        if best is None or outcome.size > best.size:
            best = outcome
        # An auth wall is a property of the site, not of our client. Escalating to
        # a heavier browser cannot change it and only wastes ~15s.
        if outcome.verdict == "auth-wall":
            break

    return best, trail  # type: ignore[return-value]


ACCESS_BY_VERDICT = {
    "ok": "OPEN",
    "thin": "PARTIAL",
    "auth-wall": "closed",
    "antibot": "closed",
    "error": "closed",
}


def content_sha256(outcome: FetchOutcome) -> str:
    """Hash of the extracted main text, so a re-fetch can be diffed against it."""
    if not outcome.ok:
        return "-"
    payload = (
        outcome.markdown.encode("utf-8")
        if outcome.kind == "html"
        else (outcome.raw or b"")
    )
    return hashlib.sha256(payload).hexdigest()


def build_meta(
    url: str,
    outcome: FetchOutcome,
    robots: dict,
    trail: list[dict],
    overridden: bool,
    snapshot: str = "-",
) -> dict:
    return {
        "url": url,
        "access": ACCESS_BY_VERDICT[outcome.verdict],
        "fetch_tier": outcome.tier if outcome.ok else "-",
        "http_status": outcome.status,
        "verdict": outcome.verdict,
        "note": outcome.note,
        "chars": outcome.size,
        "content_kind": outcome.kind,
        "fetched": date.today().isoformat(),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "robots_allowed": robots["allowed"],
        "robots_ai_disallowed": robots["ai_disallowed"],
        "robots_unreachable": robots.get("unreachable", False),
        "robots_overridden": overridden,
        "content_sha256": content_sha256(outcome),
        "snapshot": snapshot,
        "text": "-",
        "trail": trail,
    }


def pdf_to_text(raw: bytes) -> str:
    # WHY: imported here so a run that never meets a PDF does not pay for pypdf,
    # and a broken PDF costs the text file, not the fetch: the PDF itself is kept.
    import io

    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(raw))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception as e:  # noqa: BLE001
        print(f"  PDF text extraction failed: {type(e).__name__}: {e}", file=sys.stderr)
        return ""


def save_text_for_quotes(out: Path, outcome: FetchOutcome) -> str:
    if outcome.kind in ("html", "text", "feed"):
        return str(out)
    if outcome.kind == "pdf":
        text = pdf_to_text(outcome.raw or b"")
        if text.strip():
            txt = out.with_suffix(".txt")
            txt.write_text(text, encoding="utf-8")
            return str(txt)
    return "-"


def frontmatter_lines(meta: dict) -> str:
    """The subset a sub-agent pastes straight into sources/NN_slug.md."""
    lines = [
        f"access: {meta['access']}",
        f"fetched: {meta['fetched']}",
        f"fetch_tier: {meta['fetch_tier']}",
        f"content_sha256: {meta['content_sha256']}",
        f"snapshot: {meta['snapshot']}",
        f"text: {meta.get('text', '-')}",
    ]
    if meta.get("content_kind") not in (None, "html"):
        lines.append(f"content_kind: {meta['content_kind']}")
    if meta.get("robots_unreachable"):
        lines.append("robots: unreachable")
    notes = []
    if meta.get("resolved_from"):
        notes.append(f"open copy via {meta['route']}: {meta['url']}")
    if meta["robots_overridden"]:
        notes.append("robots-disallowed, operator-overridden")
    elif meta["robots_ai_disallowed"]:
        blocked = ",".join(meta["robots_ai_disallowed"])
        notes.append(f"site excludes AI crawlers ({blocked}); generic access permitted")
    if notes:
        lines.append("fetch_note: " + "; ".join(notes))
    return "\n".join(lines)


ROUTES_FILE = (
    Path(__file__).resolve().parents[1] / "references" / "fallback_routes.yaml"
)

FEED_MARKERS = ("<rss", "<feed", "<?xml", "<rdf:rdf")


def load_routes(path: Path | None = None) -> dict:
    """Load the curated domain -> route map. A missing file is not fatal."""
    import yaml

    path = path or ROUTES_FILE
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        return {}
    return data if isinstance(data, dict) else {}


def registrable_domain(url: str) -> str:
    """example.co.uk from https://feeds.example.co.uk/x — public-suffix aware."""
    host = (urlparse(url).hostname or "").lower()
    try:
        from tld import get_fld

        return get_fld(url, fail_silently=True) or host.removeprefix("www.")
    except ImportError:
        return host.removeprefix("www.")


def resolve_routes(url: str, routes: dict) -> tuple[str, dict]:
    """Match the URL's domain against the curated map. Returns (key, entry)."""
    domains = routes.get("domains") or {}
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    fld = registrable_domain(url)
    for candidate in (host, fld):
        if candidate in domains:
            return candidate, domains[candidate]
    # Longest suffix wins: feeds.bbci.co.uk should not shadow a bbc.co.uk entry.
    for key in sorted(domains, key=len, reverse=True):
        if host == key or host.endswith("." + key):
            return key, domains[key]
    return "", {}


def probe_wellknown_feeds(
    url: str, routes: dict, timeout: int, crawl_delay: float | None = None
) -> list[str]:
    """Try the generic feed paths for a domain with no curated entry.

    Feeds are usually generated by a separate pipeline and escape the anti-bot
    layer that guards the HTML, so this is cheap and lands more often than it
    has any right to.

    This is the only place the tool sends several requests to one host in a row,
    so it is the only place a robots.txt Crawl-delay means anything. Honour it —
    capped, because some sites publish delays measured in minutes and we are
    making at most seven requests.
    """
    import time

    parts = urlparse(url)
    base = f"{parts.scheme}://{parts.netloc}"
    pause = min(float(crawl_delay or 0), MAX_CRAWL_DELAY)
    found = []
    for i, suffix in enumerate(routes.get("wellknown_feeds") or []):
        if i and pause:
            time.sleep(pause)
        try:
            resp = guarded_get(base + suffix, timeout, impersonate="chrome")
        except Exception:  # noqa: BLE001 - probing, failures are expected
            continue
        if resp.status != 200 or not resp.body:
            continue
        head = decode_robots(resp.body)[:400].lstrip().lower()
        if any(marker in head for marker in FEED_MARKERS):
            # First hit is enough: /feed, /feed/ and /rss usually redirect to one
            # another, and three identical entries is noise, not three options.
            found.append(f"{base + suffix}  ({len(resp.body)} B)")
            break
    return found


def format_fallback_report(url: str, routes: dict, probed: list[str] | None) -> str:
    """What to try instead, once the HTML door is confirmed shut."""
    key, entry = resolve_routes(url, routes)
    out: list[str] = []

    if entry:
        out.append(f"Known routes for {key}:")
        if entry.get("note"):
            out.append(f"  note: {' '.join(str(entry['note']).split())}")
        for route in entry.get("routes") or []:
            auth = route.get("auth", "?")
            line = f"  [{route.get('type', '?')}] {route.get('url', '')}"
            out.append(line)
            detail = f"        auth: {auth}"
            if route.get("catalog"):
                detail += f"  ·  api_sources/{route['catalog']}"
            if route.get("verified"):
                detail += f"  ·  verified: {route['verified']}"
            out.append(detail)
    else:
        out.append(f"No curated route for {registrable_domain(url) or url}.")

    if probed:
        out.append("Live feed probe found:")
        out.extend(f"  [feed] {f}" for f in probed)
    elif probed is not None and not entry:
        out.append("Live feed probe found nothing at the well-known paths.")

    archive = (routes.get("archive") or {}).get("availability")
    if archive:
        out.append(f"Archive snapshot: {archive.format(url=url)}")
        out.append(
            "  (a snapshot answers 'what was there', not 'what is there' — record as_of)"
        )
    return "\n".join(out)


class OpenCopy(NamedTuple):
    outcome: FetchOutcome
    trail: list[dict]
    robots: dict
    url: str
    route: str


def fetch_open_copy(
    url: str, ua_token: str, timeout: int, tier: str | None, tried: list[dict],
    lookup=None,
) -> OpenCopy | None:
    for cand in (lookup or oa_resolve.open_copies_to_try_first)(url):
        entry = {"url": cand.url, "route": cand.route}
        tried.append(entry)
        if not host_is_public(cand.url):
            entry["result"] = "non-public address"
            continue
        robots = check_robots(cand.url, ua_token, timeout)
        if not robots["allowed"]:
            entry["result"] = "robots-disallowed"
            continue
        outcome, trail = run_ladder(cand.url, timeout, tier)
        entry["result"] = outcome.verdict
        if outcome.ok:
            return OpenCopy(outcome, trail, robots, cand.url, cand.route)
    return None


def main(argv: list[str] | None = None) -> int:
    _pin_system_dns()
    ap = argparse.ArgumentParser(
        prog="fetch_source.py",
        description="Phase 4 fallback fetcher. Use only after WebFetch has failed.",
    )
    ap.add_argument("url")
    ap.add_argument(
        "-o", "--out", type=Path, help="write markdown here (default: stdout)"
    )
    ap.add_argument("--meta", type=Path, help="write the full JSON metadata here")
    ap.add_argument("--timeout", type=int, default=30, help="per-tier timeout, seconds")
    ap.add_argument(
        "--tier", choices=sorted(TIERS), help="force one tier instead of the ladder"
    )
    ap.add_argument(
        "--ua-token", default=DEFAULT_UA_TOKEN, help="robots.txt identity to honour"
    )
    ap.add_argument(
        "--ignore-robots",
        action="store_true",
        help="fetch even when robots.txt disallows this path (recorded in the metadata)",
    )
    ap.add_argument(
        "--no-probe",
        action="store_true",
        help="on a block, do not live-probe the well-known feed paths",
    )
    ap.add_argument(
        "--no-snapshot",
        action="store_true",
        help="do not save a raw copy of the fetched body next to --out",
    )
    args = ap.parse_args(argv)

    if not host_is_public(args.url):
        print(f"refusing a non-public address: {args.url}", file=sys.stderr)
        return 5

    tried: list[dict] = []
    copy = fetch_open_copy(args.url, args.ua_token, args.timeout, args.tier, tried)
    if copy:
        print(f"open copy via {copy.route}: {copy.url}", file=sys.stderr)
        outcome, trail, robots = copy.outcome, copy.trail, copy.robots
        meta = build_meta(copy.url, outcome, robots, trail, False)
        meta.update(resolved_from=args.url, route=copy.route, open_copies_tried=tried)
        return write_result(args, outcome, meta, robots)

    robots = check_robots(args.url, args.ua_token, args.timeout)
    overridden = False
    if not robots["allowed"]:
        if not args.ignore_robots:
            if robots.get("unreachable"):
                print(
                    f"robots.txt could not be fetched ({robots['error']}): {robots['robots_url']}\n"
                    "Unreachable is treated as disallow, not as allow (RFC 9309 §2.3.1.4).\n"
                    "Pass --ignore-robots to override; the override is stamped into the source file.",
                    file=sys.stderr,
                )
            else:
                print(
                    f"robots.txt disallows this path for a generic client: {robots['robots_url']}\n"
                    "This is a site-wide exclusion, not an AI-specific one.\n"
                    "Pass --ignore-robots to override; the override is stamped into the source file.",
                    file=sys.stderr,
                )
            return 3
        overridden = True

    outcome, trail = run_ladder(args.url, args.timeout, args.tier)
    meta = build_meta(args.url, outcome, robots, trail, overridden)
    if tried:
        meta["open_copies_tried"] = tried
    return write_result(args, outcome, meta, robots)


def write_result(args: argparse.Namespace, outcome: FetchOutcome, meta: dict, robots: dict) -> int:
    if args.meta:
        args.meta.parent.mkdir(parents=True, exist_ok=True)
        args.meta.write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    if outcome.ok:
        if args.out:
            out = args.out
            if outcome.kind != "html":
                out = out.with_suffix(SUFFIX_BY_KIND.get(outcome.kind, out.suffix))
            out.parent.mkdir(parents=True, exist_ok=True)
            if outcome.kind == "html":
                out.write_text(outcome.markdown, encoding="utf-8")
            else:
                out.write_bytes(outcome.raw or b"")
            meta["out"] = str(out)
            meta["text"] = save_text_for_quotes(out, outcome)
            if not args.no_snapshot:
                snap_ext = (
                    ".snapshot.html" if outcome.kind == "html" else ".snapshot.bin"
                )
                snap_path = out.with_name(out.stem + snap_ext)
                snap_path.write_bytes(outcome.raw or b"")
                meta["snapshot"] = str(snap_path)
            print(
                f"ok  tier={outcome.tier}  kind={outcome.kind}  status={outcome.status}  "
                f"size={outcome.size}  -> {out}",
                file=sys.stderr,
            )
            if outcome.kind == "pdf":
                print(
                    "  PDF saved as-is; its text layer is in `text:` (quote from there, "
                    "check_source_quotes.py matches against it). No text layer (a scan): read "
                    "the PDF with the Read tool, and its quotes stay unchecked.",
                    file=sys.stderr,
                )
            elif outcome.kind == "feed":
                print(
                    "  Feed saved verbatim. It gives title/date/summary/URL per item — "
                    "not full article text. Quote a summary as a summary.",
                    file=sys.stderr,
                )
            if args.meta:
                args.meta.write_text(
                    json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
                )
        elif outcome.kind == "html":
            sys.stdout.write(outcome.markdown)
        else:
            sys.stdout.buffer.write(outcome.raw or b"")
        print(frontmatter_lines(meta), file=sys.stderr)
        return 0

    print(
        f"blocked  verdict={outcome.verdict}  tier={outcome.tier}  status={outcome.status}  {outcome.note}",
        file=sys.stderr,
    )
    if outcome.verdict in ("auth-wall", "antibot"):
        print(
            "The HTML door is shut and stays shut — this tool does not force it.\n"
            "The same content is usually served through a door the site keeps open:",
            file=sys.stderr,
        )
        routes = load_routes()
        key, _ = resolve_routes(args.url, routes)
        probed = (
            None
            if args.no_probe
            else probe_wellknown_feeds(args.url, routes, 10, robots.get("crawl_delay"))
        )
        if not key or probed:
            meta["fallback_probed_feeds"] = probed or []
        report = format_fallback_report(args.url, routes, probed)
        print(report, file=sys.stderr)
        print(
            "Nothing here either? channels.md fallback chain, then access: closed.",
            file=sys.stderr,
        )
        meta["fallback_domain"] = key
        if args.meta:
            args.meta.write_text(
                json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
            )
        return 4
    return 5


if __name__ == "__main__":
    raise SystemExit(main())
