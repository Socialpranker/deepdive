#!/usr/bin/env python3
"""
LLM provider interface for the model-agnostic runner (SCAFFOLD).

One interface, swappable backends. The methodology never references a model name —
it asks for a `model_tier` (strong/mid/cheap) and the provider maps it. That mapping
is the only thing that changes between Claude, OpenAI, and a local model.

DryRunProvider needs no network (deterministic, for CI). ClaudeProvider and
OpenAICompatProvider call their real SDKs; build_provider resolves provider + keys.
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import time
from typing import Callable, Protocol, runtime_checkable

try:
    from .scoring import hypothesis_ids
except ImportError:  # run as a script
    from scoring import hypothesis_ids

TIERS = ("strong", "mid", "cheap")
SEARCH_TRIGGERS = ("empty_result", "citation_lead", "unexpected_finding", "contradiction")

# WHY: Opus 5.6 / Sonnet 5.6 always think (thinking can't be disabled) and the
# thinking tokens count against max_tokens — 4096 truncated structured output.
MAX_TOKENS = 16000

# --- Stage 2: structured-output schema for the web_search signals call ---
# Constraints (Anthropic structured outputs): every object needs
# additionalProperties:false; no min/max length, no minItems, no recursion.
_SIGNAL_SCHEMA = {
    "type": "object",
    "properties": {
        "fired": {"type": "boolean"},
        "detail": {"type": ["string", "null"]},
    },
    "required": ["fired", "detail"],
    "additionalProperties": False,
}
_SOURCE_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "url": {"type": "string"},
        "title": {"type": "string"},
        "claim": {"type": "string"},
    },
    "required": ["id", "url", "title", "claim"],
    "additionalProperties": False,
}
SIGNALS_SCHEMA = {
    "type": "object",
    "properties": {
        "sources": {"type": "array", "items": _SOURCE_SCHEMA},
        "signals": {
            "type": "object",
            "properties": {t: _SIGNAL_SCHEMA for t in SEARCH_TRIGGERS},
            "required": list(SEARCH_TRIGGERS),
            "additionalProperties": False,
        },
    },
    "required": ["sources", "signals"],
    "additionalProperties": False,
}

SOURCE_TYPES = ("Primary", "Academic", "Industry-media", "General-media",
                "Expert-blog", "Forum", "Other")
STANCES = ("supports", "contradicts", "partial", "neutral")

_SCORE_ITEM_SCHEMA = {
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "credibility": {"type": "integer"},
        "recency": {"type": "integer"},
        "bias": {"type": "integer"},
        "type": {"type": "string", "enum": list(SOURCE_TYPES)},
    },
    "required": ["id", "credibility", "recency", "bias", "type"],
    "additionalProperties": False,
}
SCORE_SCHEMA = {
    "type": "object",
    "properties": {"sources": {"type": "array", "items": _SCORE_ITEM_SCHEMA}},
    "required": ["sources"],
    "additionalProperties": False,
}

_SEARCH_PROMPT = (
    "Search the web to answer this sub-question for a research report. "
    "Cite concrete sources.\n\nSub-question: {subquery}"
)
_SCORE_PROMPT = (
    "Score each source on three axes (integers 1-5) using this rubric:\n"
    "- credibility: 5=peer-reviewed/official/primary, 3=quality edited media, 1=anonymous forum.\n"
    "- recency: 5=current, 1=clearly outdated for the question.\n"
    "- bias: 5=neutral/balanced, 1=strongly partisan or promotional.\n"
    "Classify `type` as one of: Primary, Academic, Industry-media, General-media, "
    "Expert-blog, Forum, Other.\n"
    "For `hypothesis_evidence`, judge each hypothesis id against the source: "
    "supports | contradicts | partial | neutral.\n\n"
    "Hypotheses:\n{hypotheses}\n\nSources:\n{sources}\n"
)
_SIGNALS_PROMPT = (
    "You just researched a sub-question. Return JSON matching the schema: a list "
    "of `sources` (id, url, title, claim) and a `signals` object. For each signal, "
    "set fired=true with a short detail only if it genuinely applies:\n"
    "- empty_result: the search found nothing useful\n"
    "- citation_lead: a source points to another worth chasing\n"
    "- unexpected_finding: a result contradicts the premise or surprises\n"
    "- contradiction: two sources disagree\n\n"
    "Sub-question: {subquery}\n\nYour findings:\n{answer}\n\nSources:\n{sources}"
)


def run_parallel(thunks: list[Callable[[], str]], *, limit: int = 5) -> list[str]:
    """Run N thunks concurrently. Result order == input order.
    Any exception propagates (fail-loud)."""
    if not thunks:
        return []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(limit, len(thunks))) as ex:
        futures = [ex.submit(fn) for fn in thunks]
        return [f.result() for f in futures]


@runtime_checkable
class LLMProvider(Protocol):
    name: str

    def complete(self, prompt: str, *, system: str = "", model_tier: str = "mid") -> str:
        """Single completion at the given tier."""
        ...

    def fanout(self, tasks: list[str], *, model_tier: str = "cheap") -> list[str]:
        """Run N independent tasks (the Phase-4 search fan-out)."""
        ...

    def search(self, subquery: str, *, subquestion_id: str = "Q0", model_tier: str = "cheap") -> dict:
        """One sub-agent search round. Returns an agent-output blob:
            {"subquestion_id": str,
             "sources": [{"id": str, "url": str, "title": str, "claim": str}, ...],
             "signals": {trigger: {"fired": bool, "detail": str | None}}}
        where trigger in ("empty_result", "citation_lead", "unexpected_finding", "contradiction").
        The shape matches what runner.adaptive.parse_signals consumes."""
        ...

    def score(self, sources: list[dict], hypotheses: list[str],
              *, model_tier: str = "cheap") -> dict:
        """Phase 5 per-source scoring. Returns
            {"sources": [{"id", "credibility", "recency", "bias", "type",
                          "hypothesis_evidence": {Hn: stance}}, ...]}.
        Does NOT compute `total` — that is summed in Python (runner.scoring.compute_total)."""
        ...


class DryRunProvider:
    """Deterministic, no-network provider. Produces stable placeholder text so the
    orchestrator can run end-to-end in CI and the output validates structurally."""

    name = "dryrun"

    def complete(self, prompt: str, *, system: str = "", model_tier: str = "mid") -> str:
        assert model_tier in TIERS, f"unknown tier {model_tier}"
        h = hashlib.sha1((system + prompt).encode()).hexdigest()[:8]
        first_line = next(iter(prompt.strip().splitlines()), "")
        return f"[dryrun:{model_tier}:{h}] " + first_line[:80]

    def fanout(self, tasks: list[str], *, model_tier: str = "cheap") -> list[str]:
        # local thread pool mirrors real sub-agent parallelism without any model
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(5, len(tasks) or 1)) as ex:
            return list(ex.map(lambda t: self.complete(t, model_tier=model_tier), tasks))

    def search(self, subquery: str, *, subquestion_id: str = "Q0", model_tier: str = "cheap") -> dict:
        assert model_tier in TIERS, f"unknown tier {model_tier}"
        h = hashlib.sha1(subquery.encode()).hexdigest()[:8]
        sources = [
            {"id": f"s{h[:4]}{i}", "url": f"https://example.com/source-{h}-{i}",
             "title": f"Fixture source {i} for {subquery[:40]}",
             "claim": f"(dryrun claim {i})"}
            for i in range(1, 3)
        ]
        signals = {t: {"fired": False, "detail": None} for t in SEARCH_TRIGGERS}
        return {"subquestion_id": subquestion_id, "sources": sources, "signals": signals}

    def score(self, sources: list[dict], hypotheses: list[str],
              *, model_tier: str = "cheap") -> dict:
        assert model_tier in TIERS, f"unknown tier {model_tier}"
        hids = hypothesis_ids(hypotheses)
        scored = []
        for src in sources:
            h = hashlib.sha1(src["id"].encode()).hexdigest()
            cred = int(h[0], 16) % 5 + 1
            rec = int(h[1], 16) % 5 + 1
            bias = int(h[2], 16) % 5 + 1
            stype = SOURCE_TYPES[int(h[3], 16) % len(SOURCE_TYPES)]
            evidence = {hid: STANCES[int(h[4 + i % 4], 16) % len(STANCES)]
                        for i, hid in enumerate(hids)}
            scored.append({"id": src["id"], "credibility": cred, "recency": rec,
                           "bias": bias, "type": stype, "hypothesis_evidence": evidence})
        return {"sources": scored}


def _empty_signals() -> dict:
    return {t: {"fired": False, "detail": None} for t in SEARCH_TRIGGERS}


def _parse_call2(resp, subquestion_id: str) -> dict:
    """Parse the structured-output call-2 response into a contract blob.

    Fail-safe: malformed JSON, a refusal, or a missing signals block yields a
    valid blob with empty sources and all-fired:false signals — never raises,
    so one bad cheap-model turn can't break the loop (mirrors parse_signals).
    subquestion_id is always the caller's value, never the model's.
    """
    if getattr(resp, "stop_reason", None) == "schema_enforcement_failed":
        return {"subquestion_id": subquestion_id, "sources": [], "signals": _empty_signals()}

    text = "".join(
        getattr(b, "text", "") for b in (getattr(resp, "content", []) or [])
        if getattr(b, "type", None) == "text"
    )
    try:
        data = json.loads(text)
        assert isinstance(data, dict)
    except (ValueError, AssertionError):
        return {"subquestion_id": subquestion_id, "sources": [], "signals": _empty_signals()}

    sources = data.get("sources")
    if not isinstance(sources, list):
        sources = []
    signals = data.get("signals")
    if not isinstance(signals, dict):
        signals = _empty_signals()
    return {"subquestion_id": subquestion_id, "sources": sources, "signals": signals}


def _collect_call1(resp) -> tuple[str, list[dict]]:
    """From a web_search call-1 response, return (answer_text, raw_sources).

    raw_sources are {url, title} dicts harvested from web_search_tool_result
    blocks. Defensive: tolerate blocks missing url/title (skip), and a
    tool-result block whose .content is not a list.
    """
    texts: list[str] = []
    sources: list[dict] = []
    for block in getattr(resp, "content", []) or []:
        btype = getattr(block, "type", None)
        if btype == "text":
            texts.append(getattr(block, "text", ""))
        elif btype == "web_search_tool_result":
            for item in getattr(block, "content", []) or []:
                url = getattr(item, "url", None)
                if not url:
                    continue
                sources.append({"url": url, "title": getattr(item, "title", "") or ""})
    return "".join(texts), sources


def _raise_on_refusal(msg) -> None:
    """A refusal is HTTP 200 with stop_reason "refusal" and no usable text."""
    if getattr(msg, "stop_reason", None) == "refusal":
        category = getattr(getattr(msg, "stop_details", None), "category", None)
        raise RuntimeError(f"Claude refusal (category={category})")


class ClaudeProvider:
    """Adapter for Claude via the anthropic SDK. fanout = N parallel complete()
    calls (ThreadPoolExecutor); complete() maps tiers to Opus/Sonnet/Haiku."""

    name = "claude"
    TIER_MODEL = {"strong": "claude-opus-5-6", "mid": "claude-sonnet-5-6", "cheap": "claude-haiku-5-5"}

    def __init__(self, client=None, *, model_override: str | None = None, max_concurrency: int = 5):
        if client is None:
            import anthropic
            client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
        self.client = client
        self.model_override = model_override
        self.max_concurrency = max_concurrency

    def _model_for(self, tier: str) -> str:
        assert tier in TIERS, f"unknown tier {tier}"
        return self.model_override or self.TIER_MODEL[tier]

    def _search_model(self, tier: str) -> str:
        # web_search_20260209 is documented for opus/sonnet/fable, NOT haiku.
        # The orchestrator passes tier="cheap" (= haiku) for search; override to
        # mid (sonnet) which supports the tool. model_override still wins.
        return self.model_override or self.TIER_MODEL["mid"]

    def _effort_for(self, model: str) -> dict:
        # WHY: Sonnet 5.6 defaults to effort medium, 5.5 defaulted to high. A
        # model_override gets no effort: older models reject the parameter.
        return {"effort": "high"} if model == self.TIER_MODEL["mid"] else {}

    def complete(self, prompt: str, *, system: str = "", model_tier: str = "mid") -> str:
        import anthropic
        model = self._model_for(model_tier)
        effort = self._effort_for(model)
        msg = self.client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            system=system or anthropic.NOT_GIVEN,
            messages=[{"role": "user", "content": prompt}],
            **({"output_config": effort} if effort else {}),
        )
        _raise_on_refusal(msg)
        return "".join(b.text for b in msg.content if b.type == "text")

    def fanout(self, tasks: list[str], *, model_tier: str = "cheap") -> list[str]:
        return run_parallel(
            [lambda t=t: self.complete(t, model_tier=model_tier) for t in tasks],
            limit=self.max_concurrency,
        )

    def search(self, subquery: str, *, subquestion_id: str = "Q0", model_tier: str = "cheap") -> dict:
        model = self._search_model(model_tier)
        effort = self._effort_for(model)
        effort_arg = {"output_config": effort} if effort else {}

        # --- call 1: web_search, no structured output ---
        messages = [{"role": "user", "content": _SEARCH_PROMPT.format(subquery=subquery)}]
        resp = self.client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            tools=[{"type": "web_search_20260209", "name": "web_search"}],
            messages=messages,
            **effort_arg,
        )
        # server-side tool loop may pause after N iterations; resume until terminal
        guard = 0
        while getattr(resp, "stop_reason", None) == "pause_turn" and guard < 5:
            guard += 1
            messages = [
                {"role": "user", "content": _SEARCH_PROMPT.format(subquery=subquery)},
                {"role": "assistant", "content": resp.content},
            ]
            resp = self.client.messages.create(
                model=model,
                max_tokens=MAX_TOKENS,
                tools=[{"type": "web_search_20260209", "name": "web_search"}],
                messages=messages,
                **effort_arg,
            )
        answer_text, raw_sources = _collect_call1(resp)

        # --- call 2: structured output, NO web_search (citations + format = 400) ---
        # call-1 sources/text passed as PLAIN user text, never the tool-result blocks.
        rendered_sources = "\n".join(
            f"- {s['title']}: {s['url']}" for s in raw_sources
        ) or "(no sources found)"
        call2_prompt = _SIGNALS_PROMPT.format(
            subquery=subquery, answer=answer_text, sources=rendered_sources
        )
        resp2 = self.client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            output_config={**effort, "format": {"type": "json_schema", "schema": SIGNALS_SCHEMA}},
            messages=[{"role": "user", "content": call2_prompt}],
        )
        return _parse_call2(resp2, subquestion_id)

    def score(self, sources: list[dict], hypotheses: list[str],
              *, model_tier: str = "cheap") -> dict:
        hids = hypothesis_ids(hypotheses)
        ev_props = {hid: {"type": "string", "enum": list(STANCES)} for hid in hids}
        score_item = {
            "type": "object",
            "properties": {
                **_SCORE_ITEM_SCHEMA["properties"],
                "hypothesis_evidence": {
                    "type": "object",
                    "properties": ev_props,
                    "required": hids,
                    "additionalProperties": False,
                },
            },
            "required": [*_SCORE_ITEM_SCHEMA["required"], "hypothesis_evidence"],
            "additionalProperties": False,
        }
        schema = {
            "type": "object",
            "properties": {"sources": {"type": "array", "items": score_item}},
            "required": ["sources"],
            "additionalProperties": False,
        }
        rendered_sources = "\n".join(
            f"- [{s['id']}] {s.get('title', '')}: {s.get('url', '')} — {s.get('claim', '')}"
            for s in sources
        ) or "(no sources)"
        rendered_hyps = "\n".join(f"- {h}" for h in hypotheses) or "(none)"
        prompt = _SCORE_PROMPT.format(hypotheses=rendered_hyps, sources=rendered_sources)
        resp = self.client.messages.create(
            model=self._model_for(model_tier),
            max_tokens=MAX_TOKENS,
            output_config={"format": {"type": "json_schema", "schema": schema}},
            messages=[{"role": "user", "content": prompt}],
        )
        _raise_on_refusal(resp)
        text = "".join(b.text for b in resp.content if b.type == "text")
        return json.loads(text)


class OpenAICompatProvider:
    """Adapter for any OpenAI-compatible endpoint: OpenAI itself, OpenRouter,
    Ollama, Groq, vLLM, LM Studio. They differ only by base_url + model names."""

    name = "openai"
    TIER_MODEL = {"strong": "gpt-5", "mid": "gpt-4o", "cheap": "gpt-4o-mini"}

    def __init__(self, client=None, *, base_url: str | None = None,
                 model_override: str | None = None, max_concurrency: int = 5):
        if client is None:
            import openai
            client = openai.OpenAI(base_url=base_url)  # reads OPENAI_API_KEY
        self.client = client
        self.base_url = base_url
        self.model_override = model_override
        self.max_concurrency = max_concurrency

    def _model_for(self, tier: str) -> str:
        assert tier in TIERS, f"unknown tier {tier}"
        return self.model_override or self.TIER_MODEL[tier]

    def complete(self, prompt: str, *, system: str = "", model_tier: str = "mid") -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        model = self._model_for(model_tier)
        resp = self.client.chat.completions.create(model=model, messages=messages)
        if not resp.choices:
            raise ValueError(f"OpenAI API returned no choices (model={model})")
        return resp.choices[0].message.content or ""

    def fanout(self, tasks: list[str], *, model_tier: str = "cheap") -> list[str]:
        return run_parallel(
            [lambda t=t: self.complete(t, model_tier=model_tier) for t in tasks],
            limit=self.max_concurrency,
        )

    def search(self, subquery: str, *, subquestion_id: str = "Q0", model_tier: str = "cheap") -> dict:
        raise NotImplementedError(
            "web_search is Anthropic-specific; OpenAICompatProvider has no search backend")

    def score(self, sources: list[dict], hypotheses: list[str],
              *, model_tier: str = "cheap") -> dict:
        rendered_sources = "\n".join(
            f"- [{s['id']}] {s.get('title', '')}: {s.get('url', '')} — {s.get('claim', '')}"
            for s in sources
        ) or "(no sources)"
        rendered_hyps = "\n".join(f"- {h}" for h in hypotheses) or "(none)"
        prompt = _SCORE_PROMPT.format(hypotheses=rendered_hyps, sources=rendered_sources)
        resp = self.client.chat.completions.create(
            model=self._model_for(model_tier),
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        return json.loads(resp.choices[0].message.content)


def _to_gemini_schema(schema: dict) -> dict:
    """Convert JSON Schema subset (Anthropic-style) into Gemini response_schema."""
    if not isinstance(schema, dict):
        return schema
    out: dict = {}
    for k, v in schema.items():
        if k == "additionalProperties":
            continue
        if k == "type" and isinstance(v, list):
            non_null = [t for t in v if t != "null"]
            out["type"] = non_null[0] if non_null else "string"
            if "null" in v:
                out["nullable"] = True
        elif k == "properties" and isinstance(v, dict):
            out["properties"] = {pk: _to_gemini_schema(pv) for pk, pv in v.items()}
        elif k == "items" and isinstance(v, dict):
            out["items"] = _to_gemini_schema(v)
        else:
            out[k] = v
    return out


def _gemini_text(resp) -> str:
    """Extract text defensively from a google-genai GenerateContentResponse."""
    direct = getattr(resp, "text", None)
    if isinstance(direct, str) and direct:
        return direct
    parts_text: list[str] = []
    for cand in getattr(resp, "candidates", None) or []:
        content = getattr(cand, "content", None)
        for part in getattr(content, "parts", None) or []:
            t = getattr(part, "text", None)
            if isinstance(t, str):
                parts_text.append(t)
    return "".join(parts_text)


def _collect_gemini_grounding(resp) -> tuple[str, list[dict]]:
    """Extract answer text and grounded web sources from Gemini Search Grounding."""
    answer_text = _gemini_text(resp)
    sources: list[dict] = []
    seen_urls: set[str] = set()
    for cand in getattr(resp, "candidates", None) or []:
        gm = getattr(cand, "grounding_metadata", None)
        chunks = getattr(gm, "grounding_chunks", None) or []
        for chunk in chunks:
            web = getattr(chunk, "web", None)
            url = getattr(web, "uri", None) if web is not None else None
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            title = (getattr(web, "title", None) if web is not None else "") or ""
            sources.append(
                {"url": url, "title": title, "discovery_path": "google-grounding"}
            )
    return answer_text, sources


class GeminiProvider:
    """Adapter for Google Gemini via google-genai SDK (Search Grounding,
    URL Context, Structured Outputs, and Interactions API Deep Research)."""

    name = "gemini"
    TIER_MODEL = {
        "strong": "gemini-2.5-pro",
        "mid": "gemini-2.5-flash",
        "cheap": "gemini-2.5-flash-lite",
    }

    def __init__(self, client=None, *, model_override: str | None = None, max_concurrency: int = 5):
        if client is None:
            from google import genai  # type: ignore[import-not-found]

            api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            client = genai.Client(api_key=api_key) if api_key else genai.Client()
        self.client = client
        self.model_override = model_override
        self.max_concurrency = max_concurrency
        self.tier_models = {
            "strong": os.environ.get("DEEPDIVE_GEMINI_STRONG", self.TIER_MODEL["strong"]),
            "mid": os.environ.get("DEEPDIVE_GEMINI_MID", self.TIER_MODEL["mid"]),
            "cheap": os.environ.get("DEEPDIVE_GEMINI_CHEAP", self.TIER_MODEL["cheap"]),
        }

    def _model_for(self, tier: str) -> str:
        assert tier in TIERS, f"unknown tier {tier}"
        return self.model_override or self.tier_models[tier]

    def complete(self, prompt: str, *, system: str = "", model_tier: str = "mid") -> str:
        kwargs: dict = {
            "model": self._model_for(model_tier),
            "contents": prompt,
        }
        if system:
            kwargs["config"] = {"system_instruction": system}
        resp = self.client.models.generate_content(**kwargs)
        return _gemini_text(resp)

    def fanout(self, tasks: list[str], *, model_tier: str = "cheap") -> list[str]:
        return run_parallel(
            [lambda t=t: self.complete(t, model_tier=model_tier) for t in tasks],
            limit=self.max_concurrency,
        )

    def search(
        self,
        subquery: str,
        *,
        subquestion_id: str = "Q0",
        model_tier: str = "mid",
        use_url_context: bool = False,
    ) -> dict:
        model = self._model_for(model_tier)
        tools: list[dict] = [{"google_search": {}}]
        if use_url_context:
            tools.append({"url_context": {}})

        resp1 = self.client.models.generate_content(
            model=model,
            contents=_SEARCH_PROMPT.format(subquery=subquery),
            config={"tools": tools},
        )
        answer_text, raw_sources = _collect_gemini_grounding(resp1)

        rendered_sources = "\n".join(
            f"- {s['title']}: {s['url']}" for s in raw_sources
        ) or "(no sources found)"
        call2_prompt = _SIGNALS_PROMPT.format(
            subquery=subquery, answer=answer_text, sources=rendered_sources
        )
        resp2 = self.client.models.generate_content(
            model=model,
            contents=call2_prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": _to_gemini_schema(SIGNALS_SCHEMA),
            },
        )
        text2 = _gemini_text(resp2)
        try:
            data = json.loads(text2)
            assert isinstance(data, dict)
        except (ValueError, AssertionError):
            return {"subquestion_id": subquestion_id, "sources": [], "signals": _empty_signals()}

        sources = data.get("sources")
        if not isinstance(sources, list):
            sources = []
        for s in sources:
            if isinstance(s, dict) and "discovery_path" not in s:
                s["discovery_path"] = "google-grounding"
        signals = data.get("signals")
        if not isinstance(signals, dict):
            signals = _empty_signals()
        return {"subquestion_id": subquestion_id, "sources": sources, "signals": signals}

    def score(self, sources: list[dict], hypotheses: list[str], *, model_tier: str = "cheap") -> dict:
        hids = hypothesis_ids(hypotheses)
        ev_props = {hid: {"type": "string", "enum": list(STANCES)} for hid in hids}
        score_item = {
            "type": "object",
            "properties": {
                **_SCORE_ITEM_SCHEMA["properties"],
                "hypothesis_evidence": {
                    "type": "object",
                    "properties": ev_props,
                    "required": hids,
                    "additionalProperties": False,
                },
            },
            "required": [*_SCORE_ITEM_SCHEMA["required"], "hypothesis_evidence"],
            "additionalProperties": False,
        }
        schema = {
            "type": "object",
            "properties": {"sources": {"type": "array", "items": score_item}},
            "required": ["sources"],
            "additionalProperties": False,
        }
        rendered_sources = "\n".join(
            f"- [{s['id']}] {s.get('title', '')}: {s.get('url', '')} — {s.get('claim', '')}"
            for s in sources
        ) or "(no sources)"
        rendered_hyps = "\n".join(f"- {h}" for h in hypotheses) or "(none)"
        prompt = _SCORE_PROMPT.format(hypotheses=rendered_hyps, sources=rendered_sources)
        resp = self.client.models.generate_content(
            model=self._model_for(model_tier),
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": _to_gemini_schema(schema),
            },
        )
        return json.loads(_gemini_text(resp))

    def deep_research(
        self,
        prompt: str,
        *,
        agent: str = "deep-research-preview-04-2026",
        poll_interval: float = 5.0,
        max_wait: float = 600.0,
    ) -> dict:
        """Run Gemini Deep Research via the Interactions API (background=True)."""
        interaction = self.client.interactions.create(
            input=prompt,
            agent=agent,
            background=True,
        )
        iid = getattr(interaction, "id", None)
        deadline = time.monotonic() + max_wait
        cur = interaction
        while getattr(cur, "status", None) not in ("completed", "failed", "cancelled"):
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Gemini deep_research timed out after {max_wait}s (id={iid})")
            if poll_interval > 0:
                time.sleep(poll_interval)
            cur = self.client.interactions.get(iid)

        status = getattr(cur, "status", "unknown")
        outputs = getattr(cur, "outputs", None) or []
        texts = [getattr(o, "text", "") for o in outputs if getattr(o, "text", None)]
        if status == "failed":
            err = getattr(cur, "error", None)
            raise RuntimeError(f"Gemini deep_research failed (id={iid}): {err}")
        return {
            "id": iid,
            "status": status,
            "text": "\n".join(texts),
            "outputs": outputs,
        }


def _require_env(name: str) -> None:
    if not os.environ.get(name):
        raise RuntimeError(f"{name} is not set — required for this provider. "
                           f"Export it or use --provider dryrun.")


def build_provider(name: str, *, model: str | None = None, base_url: str | None = None) -> LLMProvider:
    if name == "dryrun":
        return DryRunProvider()
    if name == "gemini":
        if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
            raise RuntimeError(
                "GEMINI_API_KEY (or GOOGLE_API_KEY) is not set — required for gemini provider."
            )
        return GeminiProvider(model_override=model)
    if name == "claude":
        _require_env("ANTHROPIC_API_KEY")
        return ClaudeProvider(model_override=model)
    if name == "openai":
        _require_env("OPENAI_API_KEY")
        return OpenAICompatProvider(base_url=base_url or os.environ.get("OPENAI_BASE_URL"),
                                    model_override=model)
    raise ValueError(f"unknown provider {name!r} (expected: dryrun|gemini|claude|openai)")
