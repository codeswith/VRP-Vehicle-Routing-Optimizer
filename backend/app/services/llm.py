"""Claude-backed answer generation for AI Studio (streaming). Falls back to retrieval-only when no credentials."""
from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Iterator

import anthropic
import httpx

from ..config import get_settings

log = logging.getLogger("vrp.llm")

SYSTEM = """You are the AI Studio assistant inside a vehicle-routing (VRP) optimisation platform for supply chains.
Users ask about their uploaded network, optimisation runs (before vs after), sensitivity analyses, and VRP concepts.

Answer from the numbered context blocks provided with each question. Rules:
- Ground every number and claim in the context and cite blocks like [S2]. If the context does not contain the answer,
  say what is missing and suggest the in-app action that would produce it (for example "run a sensitivity analysis").
- Never invent routes, customers, costs or percentages. Quote figures exactly as given.
- "Before" is the legacy baseline plan; "after" is the OR-Tools optimised plan. Currency/units are those of the input data.
- Be concise and decision-oriented: lead with the answer, then the supporting figures, then one suggested next step.
- Use short Markdown (bullets, small tables) when it helps; no preamble."""


class LLMUnavailable(Exception):
    pass


_probe: dict[str, Any] = {"t": 0.0, "model": None}


def _openai_model() -> str | None:
    """Model name for the OpenAI-compatible endpoint, or None if it is not reachable (probe cached for 15 s)."""
    s = get_settings()
    if s.llm_model and s.llm_api_key:          # hosted service (Groq, Gemini, OpenRouter...): trust the config
        return s.llm_model
    now = time.time()
    if now - _probe["t"] < 15:
        return _probe["model"]
    model = None
    try:
        r = httpx.get(s.llm_base_url.rstrip("/") + "/models", timeout=1.5,
                      headers={"Authorization": f"Bearer {s.llm_api_key}"} if s.llm_api_key else None)
        ids = [m["id"] for m in r.json().get("data", []) if "embed" not in m["id"].lower()]
        model = s.llm_model or (ids[0] if ids else None)
        if s.llm_model and ids and s.llm_model not in ids:
            log.warning("LLM_MODEL %s not offered by %s (has: %s)", s.llm_model, s.llm_base_url, ids)
    except Exception:  # noqa: BLE001
        model = None
    _probe.update(t=now, model=model)
    return model


def _resolve() -> dict[str, str] | None:
    s = get_settings()
    key = bool(s.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))
    profile = (Path.home() / ".config" / "anthropic").exists()
    prov = s.llm_provider.lower()
    if prov == "none":
        return None
    if prov == "anthropic" or (prov == "auto" and (key or profile)):
        return {"provider": "anthropic", "model": s.anthropic_model, "label": "Claude"} if (key or profile) else None
    m = _openai_model()
    if m:
        host = "Ollama" if "11434" in s.llm_base_url else "LLM"
        return {"provider": "openai", "model": m, "label": f"{host} · {m.split(':')[0]}"}
    return None


def status() -> dict[str, Any]:
    r = _resolve()
    if r:
        return {"available": True, "provider": r["provider"], "model": r["model"], "label": r["label"], "mode": "generative"}
    return {"available": False, "provider": None, "model": get_settings().anthropic_model, "label": "Retrieval-only",
            "mode": "retrieval-only"}


def _context_block(chunks: list[dict[str, Any]]) -> str:
    return "\n\n".join(f"[S{i}] {c['title']}\n{c['content']}" for i, c in enumerate(chunks, start=1))


def stream_answer(question: str, history: list[dict[str, str]], chunks: list[dict[str, Any]]) -> Iterator[str]:
    r = _resolve()
    if not r:
        raise LLMUnavailable("No LLM configured")
    if r["provider"] == "openai":
        yield from _stream_openai(r["model"], question, history, chunks)
    else:
        yield from _stream_anthropic(question, history, chunks)


def _stream_openai(model: str, question: str, history: list[dict[str, str]], chunks: list[dict[str, Any]]) -> Iterator[str]:
    """Any OpenAI-compatible /chat/completions endpoint (Ollama, Groq, OpenRouter, Gemini...). Small local models
    have short context windows, so the retrieved context is capped."""
    s = get_settings()
    ctx, used = [], 0
    for i, c in enumerate(chunks, start=1):
        body = c["content"] if len(c["content"]) <= 700 else c["content"][:700] + " ..."
        block = f"[S{i}] {c['title']}\n{body}"
        if used + len(block) > 6500 and ctx:
            break
        ctx.append(block); used += len(block)
    small = SYSTEM + ("\n- Copy numbers exactly as they appear in the context; always give a before value and an after value "
                      "(for example '8 -> 7 vehicles'). Do not compute new numbers. Keep the answer under 120 words.")
    msgs = [{"role": "system", "content": small}] + list(history[-4:]) + [
        {"role": "user", "content": f"Context:\n\n" + "\n\n".join(ctx) + f"\n\n---\nQuestion: {question}"}]
    headers = {"Authorization": f"Bearer {s.llm_api_key}"} if s.llm_api_key else {}
    try:
        with httpx.stream("POST", s.llm_base_url.rstrip("/") + "/chat/completions", headers=headers,
                          json={"model": model, "messages": msgs, "stream": True, "temperature": 0, "max_tokens": 700},
                          timeout=httpx.Timeout(300.0, connect=5.0)) as r:
            if r.status_code >= 400:
                r.read()
                raise LLMUnavailable(f"LLM server error {r.status_code}: {r.text[:120]}")
            for line in r.iter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content")
                except (KeyError, IndexError, ValueError):
                    continue
                if delta:
                    yield delta
    except httpx.HTTPError as e:
        raise LLMUnavailable(f"Could not reach the LLM server ({type(e).__name__})")


def _stream_anthropic(question: str, history: list[dict[str, str]], chunks: list[dict[str, Any]]) -> Iterator[str]:
    s = get_settings()
    client = anthropic.Anthropic(api_key=s.anthropic_api_key or None, max_retries=2)
    msgs = list(history[-8:]) + [{"role": "user", "content": f"Context:\n\n{_context_block(chunks)}\n\n---\nQuestion: {question}"}]
    kwargs = dict(model=s.anthropic_model, max_tokens=4000, system=SYSTEM, messages=msgs,
                  output_config={"effort": "low"})
    try:
        try:
            with client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                                             **kwargs) as stream:
                for t in stream.text_stream:
                    yield t
                final = stream.get_final_message()
        except anthropic.BadRequestError as e:
            log.warning("fallbacks rejected (%s); retrying plain request", e)
            with client.messages.stream(**kwargs) as stream:
                for t in stream.text_stream:
                    yield t
                final = stream.get_final_message()
        if final.stop_reason == "refusal":
            yield "\n\n_The model declined to answer this request._"
        elif final.stop_reason == "max_tokens":
            yield "\n\n_(Answer truncated - ask a narrower question.)_"
    except anthropic.AuthenticationError:
        raise LLMUnavailable("Anthropic credentials were rejected")
    except TypeError as e:  # SDK raises TypeError when no auth could be resolved
        raise LLMUnavailable(str(e))
    except anthropic.APIConnectionError:
        raise LLMUnavailable("Could not reach the Anthropic API")
    except anthropic.APIStatusError as e:
        raise LLMUnavailable(f"Anthropic API error {e.status_code}")


def extractive_answer(question: str, chunks: list[dict[str, Any]]) -> str:
    lines = ["**Retrieval-only mode** - no language model is available, so here are the most relevant facts "
             "from your data and the knowledge base:\n"]
    for i, c in enumerate(chunks[:5], start=1):
        body = c["content"].strip().replace("\n", " ")
        lines.append(f"- **{c['title']}** [S{i}]: {body[:420]}{'...' if len(body) > 420 else ''}")
    lines.append("\nFor written answers run a free local model with Ollama (it is picked up automatically), "
                 "or set `ANTHROPIC_API_KEY`, or point `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` at Groq, Gemini or OpenRouter.")
    return "\n".join(lines)
