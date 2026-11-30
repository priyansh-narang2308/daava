"""DAAVA-003: the Daava project environment resolves both Daava and starter_kit code."""
import importlib


def test_kit_importable():
    india = importlib.import_module("kit.india")
    assert india.parse_amount("12 hazaar") == 12000


def test_daava_backend_importable():
    config = importlib.import_module("apps.daava.backend.config")
    assert hasattr(config, "get_settings")


def test_no_paid_llm_sdk_dependency():
    import tomllib
    from pathlib import Path

    project = tomllib.loads((Path(__file__).resolve().parents[2] / "pyproject.toml").read_text())
    deps = " ".join(project["project"]["dependencies"]).lower()
    for banned in ("openai", "anthropic"):
        assert banned not in deps
