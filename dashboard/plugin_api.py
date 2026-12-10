"""Magpie provider catalog for the Hermes Desktop model menu.

The desktop half asks for this once every few seconds. The answer maps every
Magpie model id to the label Magpie itself displays: a concrete model
(``workbuddy/deepseek-v4.1-flash``) gets its upstream provider name, and a
routing row (``group/never-stuck``, ``auto/...``) gets Magpie's own
``routing group`` wording. Magpie's local ``/v1/models`` is the preferred
source; ``~/.config/magpie/providers.json`` is the fallback when the gateway is
not reachable. Nothing here writes to Hermes or Magpie.
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from fastapi import APIRouter

router = APIRouter()

CACHE_TTL_SECONDS = 15.0
GATEWAY_TIMEOUT_SECONDS = 1.5
DEFAULT_GATEWAY_URL = "http://127.0.0.1:3425"
ROUTING_GROUP_LABEL = "routing group"

_cache: dict[str, Any] | None = None
_cache_at = 0.0
_cache_lock = threading.Lock()


def _gateway_url() -> str:
    return (
        os.environ.get("MAGPIE_GATEWAY_URL", DEFAULT_GATEWAY_URL).strip()
        or DEFAULT_GATEWAY_URL
    ).rstrip("/")


def _config_path() -> Path:
    configured = os.environ.get("MAGPIE_CONFIG_DIR", "").strip()
    root = Path(configured).expanduser() if configured else Path.home() / ".config" / "magpie"
    return root / "providers.json"


def _provider_label(item: dict[str, Any]) -> str:
    """Magpie labels look like ``DeepSeek V4.1 Flash · WorkBuddy``."""
    raw = item.get("magpie_label")
    if isinstance(raw, str):
        for separator in (" · ", "·"):
            if separator in raw:
                tail = raw.rsplit(separator, 1)[1].strip()
                if tail:
                    return tail
    return ""


def _is_routing_row(model_id: str, label: str) -> bool:
    """A group/auto id has no single upstream: Magpie picks one per request."""
    return model_id.startswith(("group/", "auto/")) or label.lower() == ROUTING_GROUP_LABEL


def _from_gateway() -> tuple[dict[str, str], list[dict[str, str]]]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(f"{_gateway_url()}/v1/models", timeout=GATEWAY_TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read().decode("utf-8"))

    items = payload.get("data") if isinstance(payload, dict) else payload
    models: dict[str, str] = {}
    providers: dict[str, str] = {}

    for item in items or []:
        if not isinstance(item, dict):
            continue
        model_id = item.get("id")
        if not isinstance(model_id, str) or "/" not in model_id:
            continue

        label = _provider_label(item)
        if _is_routing_row(model_id, label):
            # Routing rows borrow the owned_by of whichever provider last
            # resolved them. That guess must not enter the provider map; the
            # row itself is labelled with Magpie's own wording instead, so a
            # group assigned to an agent (e.g. group/never-stuck) still shows
            # what it is in Hermes' menu.
            models[model_id] = ROUTING_GROUP_LABEL
            continue

        provider_id = item.get("owned_by")
        if not isinstance(provider_id, str) or not provider_id.strip():
            provider_id = model_id.split("/", 1)[0]
        provider_id = provider_id.strip()

        models[model_id] = label or provider_id

        current = providers.get(provider_id)
        if current is None or (current == provider_id and label):
            providers[provider_id] = label or provider_id

    return models, [{"id": key, "label": value} for key, value in providers.items()]


def _from_config() -> tuple[dict[str, str], list[dict[str, str]]]:
    try:
        data = json.loads(_config_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, []

    if not isinstance(data, dict):
        return {}, []

    models: dict[str, str] = {}
    providers: list[dict[str, str]] = []

    for item in data.get("providers") or []:
        if not isinstance(item, dict):
            continue
        provider_id = item.get("id")
        if not isinstance(provider_id, str) or not provider_id.strip():
            continue
        provider_id = provider_id.strip()
        name = item.get("name")
        label = name.strip() if isinstance(name, str) and name.strip() else provider_id
        providers.append({"id": provider_id, "label": label})

        for model in item.get("models") or []:
            if isinstance(model, str) and model:
                models[f"{provider_id}/{model}"] = label

    # Groups are Magpie's routing rows; the gateway's /v1/models is the live
    # source for them, this keeps the fallback honest while it is unreachable.
    for group in data.get("groups") or []:
        if not isinstance(group, dict):
            continue
        group_id = group.get("id")
        if isinstance(group_id, str) and group_id.strip():
            models[f"group/{group_id.strip()}"] = ROUTING_GROUP_LABEL

    return models, providers


def _build_catalog() -> dict[str, Any]:
    try:
        models, providers = _from_gateway()
        source = "gateway"
    except Exception:
        models, providers = {}, []

    if not models:
        models, providers = _from_config()
        source = "config"

    return {"source": source, "models": models, "providers": providers}


@router.get("/catalog")
def catalog() -> dict[str, Any]:
    global _cache, _cache_at

    now = time.monotonic()
    with _cache_lock:
        if _cache is not None and now - _cache_at < CACHE_TTL_SECONDS:
            return _cache

    data = _build_catalog()
    with _cache_lock:
        _cache, _cache_at = data, time.monotonic()
    return data
