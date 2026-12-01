"""Tests enforcing Track 1 README header, competitor disclosure, and result link contracts."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
APP_ROOT = REPO_ROOT / "apps" / "daava"
RESULT_REF_RE = re.compile(r"(?:apps/daava/)?(evals/results/[A-Za-z0-9._-]+\.json)")
REQUIRED_PREFIXES = ("Workflow:", "Input:", "Action:", "Proof:")


def _readme_paths() -> list[Path]:
    return [REPO_ROOT / "README.md", APP_ROOT / "README.md"]


def test_readmes_exist_and_start_with_four_mandatory_lines() -> None:
    for path in _readme_paths():
        assert path.is_file(), f"Missing required README: {path}"
        lines = path.read_text(encoding="utf-8").splitlines()
        assert len(lines) >= 4, f"{path} has fewer than 4 lines"
        for idx, prefix in enumerate(REQUIRED_PREFIXES):
            assert lines[idx].startswith(prefix), (
                f"{path} line {idx + 1} must start with {prefix!r}, got {lines[idx]!r}"
            )


def test_readmes_disclose_closest_existing_product() -> None:
    for path in _readme_paths():
        text = path.read_text(encoding="utf-8")
        assert "what already exists" in text.lower(), f"{path} missing 'What Already Exists'"
        assert "vipratech.in/use-cases/distributor-claim-recovery/" in text, (
            f"{path} missing cited closest-product URL"
        )


def test_readmes_reference_only_existing_result_json_files() -> None:
    for path in _readme_paths():
        text = path.read_text(encoding="utf-8")
        refs = RESULT_REF_RE.findall(text)
        assert refs, f"{path} should cite at least one measured JSON result file"
        for rel_path in refs:
            target = APP_ROOT / rel_path
            assert target.is_file(), f"{path} references missing result artifact: {target}"
