"""DAAVA-005: the secret scanner finds key-shaped values and never prints them.

Fake keys are assembled at runtime (prefix + random body) so this file
itself contains nothing key-shaped for the scanner to flag.
"""
import importlib.util
import random
import string
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
SCRIPT = REPO / "scripts" / "secret_scan.py"

_spec = importlib.util.spec_from_file_location("secret_scan", SCRIPT)
secret_scan = importlib.util.module_from_spec(_spec)
sys.modules["secret_scan"] = secret_scan  # dataclasses look the module up while it executes
_spec.loader.exec_module(secret_scan)

_rng = random.Random(7)


def _rand(n, alphabet=string.ascii_letters + string.digits):
    return "".join(_rng.choice(alphabet) for _ in range(n))


FAKE = {
    "sk-prefixed-api-key": "sk" + "-" + _rand(40),
    "aws-access-key-id": "AK" + "IA" + _rand(16, string.ascii_uppercase + string.digits),
    "bearer-token": "Bear" + "er " + "eyJ" + _rand(20) + "." + _rand(30),
    "plaintext-api-line": "AP" + "I=" + _rand(32),
    "assigned-secret": "KAPSO_API" + "_KEY=" + _rand(48),
}


@pytest.mark.parametrize("kind,text", FAKE.items())
def test_detects_each_key_shape(kind, text):
    found = secret_scan.scan_text(f"line one\n{text}\n", "f.txt")
    assert [(f.line, f.kind) for f in found] == [(2, kind)]


def test_private_key_block_detected():
    found = secret_scan.scan_text("-----BEGIN " + "RSA PRIVATE KEY-----\nabc\n", "k.pem")
    assert found and found[0].kind == "private-key-block"


@pytest.mark.parametrize("text", [
    "SIE_API_KEY=" + "YOUR_SIE" + "_API_KEY",
    "api_key = <your-key-here>",
    "token: ${KAPSO_API_KEY}",
    "SIE_API_KEY=",
    "sk" + "-example-0123456789abcdefghij",
    "DATA_DIR=apps/daava/data/catalogs/skus-2026",
    "kapso_api_key: str = field(default_factory=lambda: os.environ.get('KAPSO_API_KEY', ''), repr=False)",
])
def test_placeholders_and_code_are_not_findings(text):
    assert secret_scan.scan_text(text, "f.txt") == []


def test_inline_allow_marker():
    text = FAKE["sk-prefixed-api-key"] + "  # secret-scan: allow (reviewed fixture)"
    assert secret_scan.scan_text(text, "f.txt") == []


def test_allowlisted_path_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(secret_scan, "ROOT", tmp_path)
    (tmp_path / "research" / "_sources").mkdir(parents=True)
    (tmp_path / "research" / "_sources" / "doc.md").write_text(FAKE["sk-prefixed-api-key"])
    (tmp_path / "leak.env").write_text(FAKE["sk-prefixed-api-key"])
    found = secret_scan.scan_paths(["research/_sources/doc.md", "leak.env"])
    assert [f.path for f in found] == ["leak.env"]


def test_secret_scan_masks_value(tmp_path):
    secret = FAKE["sk-prefixed-api-key"]
    leak = tmp_path / "planted.txt"
    leak.write_text(f"OPENAI_KEY={secret}\n")
    r = subprocess.run([sys.executable, str(SCRIPT), str(leak)], capture_output=True, text=True)
    assert r.returncode == 1
    assert "sk-prefixed-api-key" in r.stdout and f"length {len(secret)}" in r.stdout
    assert secret not in r.stdout + r.stderr
    assert secret[3:12] not in r.stdout + r.stderr  # not even a fragment


def test_current_tree_is_clean():
    r = subprocess.run([sys.executable, str(SCRIPT)], cwd=REPO, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
