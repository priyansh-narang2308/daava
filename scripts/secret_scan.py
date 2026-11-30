#!/usr/bin/env python3
"""Secret scanner for the working tree (DAAVA-005).

Scans git-tracked and staged files (or the paths given) for credential-shaped
values. Reports `path:line: TYPE (length N)` and NEVER prints the value.
Exit 0 = clean, 1 = findings, 2 = usage error.

Allow-listing, narrowest first:
  * a line containing `secret-scan: allow` (inline, for reviewed false positives)
  * ALLOW_PATHS globs below (saved vendor docs with documented placeholder keys)
Placeholders (YOUR_API_KEY, <key>, sk-example..., xxxx, ${VAR}) are ignored.

Stdlib only.
"""
from __future__ import annotations

import argparse
import fnmatch
import math
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 2_000_000

ALLOW_PATHS = [
    # Saved third-party documentation: example keys only (audited 2026-11-30, SECURITY_AUDIT.md).
    "research/_sources/*",
    # Fictional PII fixtures: planted fake keys from experiments/gen_pii_data.py (random.Random(2026)),
    # and the baseline results that quote them.
    "research/pre_december_5/experiments/data/pii_lines.jsonl",
    "research/pre_december_5/experiments/results/baseline_pii.json",
]
INLINE_ALLOW = "secret-scan: allow"

PLACEHOLDER = re.compile(
    r"(example|sample|placeholder|dummy|your[_-]|changeme|redacted|xxxx|\*\*\*\*|<[^>]*>|\$\{|\.\.\.|"
    r"^[A-Z][A-Z0-9]*_[A-Z0-9_]+$|^sk-(test|fake|proof|evaluation|demo|secret-value)\b)",
    re.IGNORECASE,
)

RULES: list[tuple[str, re.Pattern[str], int]] = [
    # (type, pattern, group holding the value)
    ("private-key-block", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"), 0),
    ("aws-access-key-id", re.compile(r"\b(AKIA[0-9A-Z]{16})\b"), 1),
    ("sk-prefixed-api-key", re.compile(r"\b(sk-[A-Za-z0-9][A-Za-z0-9_\-]{19,})"), 1),
    ("bearer-token", re.compile(r"\bBearer\s+([A-Za-z0-9._\-]{24,})"), 1),
    ("plaintext-api-line", re.compile(r"^\s*API\s*=\s*(\S{16,})\s*$"), 1),
    ("assigned-secret", re.compile(
        r"""(?ix)\b[\w.-]*(?:api[_-]?key|secret|token|passw(?:or)?d|private[_-]?key|access[_-]?key)[\w.-]*
            \s*["']?\s*[:=]\s*["']?([A-Za-z0-9_\-+/=.]{20,})"""), 1),
]


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    length: int

    def __str__(self) -> str:  # the value is never part of the output
        return f"{self.path}:{self.line}: {self.kind} (value redacted, length {self.length})"


def _entropy(s: str) -> float:
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def _is_secret_like(kind: str, value: str) -> bool:
    if kind == "private-key-block":
        return True
    if PLACEHOLDER.search(value):
        return False
    if kind == "assigned-secret":  # generic rule: require randomness, not words or paths
        return _entropy(value) >= 3.5 and any(c.isdigit() for c in value) and "/" not in value.strip("/")
    return True


def scan_text(text: str, path: str) -> list[Finding]:
    out: list[Finding] = []
    for no, line in enumerate(text.splitlines(), 1):
        if INLINE_ALLOW in line:
            continue
        for kind, rx, grp in RULES:
            for m in rx.finditer(line):
                value = m.group(grp)
                if _is_secret_like(kind, value):
                    out.append(Finding(path, no, kind, len(value)))
                    break
            else:
                continue
            break  # one finding per line is enough to act on
    return out


def _git_files() -> list[str]:
    def run(*args: str) -> list[str]:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True)
        return [p for p in r.stdout.split("\0") if p]

    return sorted(set(run("ls-files", "-z")) | set(run("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR")))


def scan_paths(paths: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for rel in paths:
        if any(fnmatch.fnmatch(rel, g) for g in ALLOW_PATHS):
            continue
        p = (ROOT / rel) if not Path(rel).is_absolute() else Path(rel)
        if not p.is_file() or p.stat().st_size > MAX_BYTES:
            continue
        data = p.read_bytes()
        if b"\0" in data[:4096]:  # binary
            continue
        findings += scan_text(data.decode("utf-8", errors="replace"), rel)
    return findings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="*", help="files to scan (default: git tracked + staged)")
    args = ap.parse_args(argv)
    try:
        paths = args.paths or _git_files()
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"secret_scan: cannot list git files: {type(e).__name__}", file=sys.stderr)
        return 2
    findings = scan_paths(paths)
    for f in findings:
        print(f)
    print(f"secret_scan: {len(paths)} files, {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
