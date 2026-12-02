"""Tests for Kapso media downloader: SSRF allowlist, TTL/410 expiry, size caps, SHA-256 cache (DAAVA-062)."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import httpx
import pytest

from apps.daava.backend.messaging.media import (
    CompositeMediaStore,
    ExpiredMediaError,
    KapsoMediaClient,
    MediaSecurityError,
    MediaTooLargeError,
)
from apps.daava.backend.models.evidence import sha256_hex


def test_kapso_media_client_downloads_caches_by_sha256_and_sends_auth_only_to_kapso(tmp_path):
    seen_headers: list[tuple[str, dict[str, str]]] = []
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        seen_headers.append((request.url.host, dict(request.headers)))
        return httpx.Response(200, content=b"OggS-fake-voice-bytes")

    client = KapsoMediaClient(
        api_key="kapso-secret-token",
        cache_dir=tmp_path,
        transport=httpx.MockTransport(handler),
    )
    data = client.fetch("https://api.kapso.ai/v1/media/12345")
    assert data == b"OggS-fake-voice-bytes"
    assert calls == 1
    assert (tmp_path / f"{sha256_hex(data)}.bin").read_bytes() == data
    assert seen_headers[0][1].get("x-api-key") == "kapso-secret-token"

    # Second fetch returns from memory cache cleanly without upstream HTTP call
    assert client.fetch("https://api.kapso.ai/v1/media/12345") == data
    assert calls == 1

    # WhatsApp CDN host does NOT receive Kapso Bearer token
    client.fetch("https://lookaside.fbsbx.com/whatsapp/media/999")
    assert "x-api-key" not in seen_headers[1][1]


def test_kapso_media_client_blocks_ssrf_handles_expired_ttl_and_oversize(tmp_path):
    def handler(request: httpx.Request) -> httpx.Response:
        if "expired" in str(request.url):
            return httpx.Response(410)
        if "huge" in str(request.url):
            return httpx.Response(200, content=b"A" * 2048)
        return httpx.Response(200, content=b"ok")

    client = KapsoMediaClient(max_bytes=1024, transport=httpx.MockTransport(handler))

    for bad_url in (
        "http://127.0.0.1:8090/secret",
        "https://169.254.169.254/latest/meta-data",
        "https://evil.example.com/payload.ogg",
        "file:///etc/passwd",
    ):
        with pytest.raises(MediaSecurityError):
            client.fetch(bad_url)

    past = dt.datetime(2026, 12, 1, 0, 0, tzinfo=dt.timezone.utc)
    now = dt.datetime(2026, 12, 1, 0, 6, tzinfo=dt.timezone.utc)
    with pytest.raises(ExpiredMediaError, match="expired before fetch"):
        client.fetch("https://api.kapso.ai/v1/media/1", expires_at=past, now=now)

    with pytest.raises(ExpiredMediaError, match="410"):
        client.fetch("https://api.kapso.ai/v1/media/expired")

    with pytest.raises(MediaTooLargeError):
        client.fetch("https://api.kapso.ai/v1/media/huge")


def test_composite_media_routes_mock_locally_and_https_remotely():
    class StubLocal:
        def fetch(self, url: str) -> bytes:
            return b"local:" + url.encode()

    comp = CompositeMediaStore(
        local_store=StubLocal(),
        remote_store=KapsoMediaClient(transport=httpx.MockTransport(lambda req: httpx.Response(200, content=b"remote"))),
    )
    assert comp.fetch("mock://media/a.pdf") == b"local:mock://media/a.pdf"
    assert comp.fetch("https://mmg.whatsapp.net/d/audio.ogg") == b"remote"
