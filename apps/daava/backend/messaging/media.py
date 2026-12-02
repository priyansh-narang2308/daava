"""Kapso media downloader with URL allowlist, TTL enforcement, and SHA-256 cache (DAAVA-062).

Implements the `MediaFetcher` / `MediaStore` `.fetch(url) -> bytes` protocol.
Zero paths are constructed from remote URLs or filenames: downloaded bytes are
stored strictly under `<cache_dir>/<sha256>.bin`.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

import httpx

from ..models.evidence import sha256_hex

MAX_MEDIA_BYTES = 20 * 1024 * 1024  # 20 MiB ceiling
ALLOWED_MEDIA_HOSTS = frozenset({
    "api.kapso.ai",
    "lookaside.fbsbx.com",
    "scontent.whatsapp.net",
    "mmg.whatsapp.net",
})
AUTH_MEDIA_HOSTS = frozenset({"api.kapso.ai"})


class MediaSecurityError(ValueError):
    """Raised when a media URL violates HTTPS or host allowlist rules."""


class ExpiredMediaError(TimeoutError):
    """Raised when a Kapso media URL has passed its TTL or returns HTTP 403/404/410."""


class MediaTooLargeError(ValueError):
    """Raised when remote media exceeds MAX_MEDIA_BYTES."""


class MediaFetchError(RuntimeError):
    """Raised on unexpected transport or upstream HTTP failures."""


class MediaStoreProtocol(Protocol):
    def fetch(self, url: str) -> bytes: ...


def _host_matches(host: str, allowlist: frozenset[str]) -> bool:
    low = host.lower().rstrip(".")
    return any(low == h or low.endswith(f".{h}") for h in allowlist)


def validate_media_url(url: str, *, allowed_hosts: frozenset[str] = ALLOWED_MEDIA_HOSTS) -> str:
    """Validate that `url` is HTTPS and belongs to an allowlisted Kapso/WhatsApp CDN host."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise MediaSecurityError(f"media URL must be https with valid host: {url!r}")
    if not _host_matches(parsed.hostname, allowed_hosts):
        raise MediaSecurityError(f"untrusted media host {parsed.hostname!r}")
    return url.strip()


class KapsoMediaClient:
    """Safe HTTPS downloader + SHA-256 content-addressed cache for Kapso media URLs."""

    def __init__(
        self,
        *,
        api_key: str = "",
        cache_dir: Path | None = None,
        allowed_hosts: frozenset[str] = ALLOWED_MEDIA_HOSTS,
        auth_hosts: frozenset[str] = AUTH_MEDIA_HOSTS,
        max_bytes: int = MAX_MEDIA_BYTES,
        timeout_s: float = 15.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.api_key = api_key
        self.cache_dir = cache_dir
        self.allowed_hosts = allowed_hosts
        self.auth_hosts = auth_hosts
        self.max_bytes = max_bytes
        self.timeout_s = timeout_s
        self._transport = transport
        self._mem_cache: dict[str, bytes] = {}

    def fetch(
        self,
        url: str,
        *,
        expires_at: dt.datetime | None = None,
        now: dt.datetime | None = None,
    ) -> bytes:
        """Download or serve cached media bytes; raises `ExpiredMediaError` on TTL/410 expiry."""
        current = now or dt.datetime.now(dt.timezone.utc)
        if expires_at is not None and current >= expires_at:
            raise ExpiredMediaError("Kapso media URL expired before fetch")

        clean_url = validate_media_url(url, allowed_hosts=self.allowed_hosts)
        if clean_url in self._mem_cache:
            return self._mem_cache[clean_url]

        host = urlparse(clean_url).hostname or ""
        headers: dict[str, str] = {}
        if self.api_key and _host_matches(host, self.auth_hosts):
            headers["Authorization"] = f"Bearer {self.api_key}"
            headers["X-API-Key"] = self.api_key

        try:
            with httpx.Client(timeout=self.timeout_s, transport=self._transport, follow_redirects=False) as client:
                resp = client.get(clean_url, headers=headers)
        except httpx.HTTPError as exc:
            raise MediaFetchError(f"failed fetching media: {exc}") from exc

        if resp.status_code in (401, 403, 404, 410):
            raise ExpiredMediaError(f"media URL unavailable/expired (HTTP {resp.status_code})")
        if resp.status_code >= 400:
            raise MediaFetchError(f"media upstream HTTP {resp.status_code}")

        cl_raw = resp.headers.get("Content-Length")
        if cl_raw and cl_raw.isdigit() and int(cl_raw) > self.max_bytes:
            raise MediaTooLargeError(f"media Content-Length {cl_raw} exceeds {self.max_bytes}")

        raw = resp.content
        if not raw:
            raise MediaFetchError("downloaded media payload is empty")
        if len(raw) > self.max_bytes:
            raise MediaTooLargeError(f"media size {len(raw)} exceeds {self.max_bytes}")

        digest = sha256_hex(raw)
        if self.cache_dir is not None:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            target = self.cache_dir / f"{digest}.bin"
            if not target.exists():
                target.write_bytes(raw)
        self._mem_cache[clean_url] = raw
        return raw


class CompositeMediaStore:
    """Routes synthetic `mock://` fixture URLs locally and `https://` to KapsoMediaClient."""

    def __init__(
        self,
        local_store: MediaStoreProtocol | None = None,
        remote_store: MediaStoreProtocol | None = None,
    ) -> None:
        self.local_store = local_store
        self.remote_store = remote_store

    def fetch(self, url: str) -> bytes:
        if url.startswith("mock://"):
            if self.local_store is None:
                raise FileNotFoundError(f"local fixture media disabled for {url}")
            return self.local_store.fetch(url)
        if self.remote_store is None:
            raise ExpiredMediaError("remote Kapso media client not configured")
        return self.remote_store.fetch(url)
