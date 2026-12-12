#!/usr/bin/env python3
"""Keep Claude Code's copy of the agent skills in step with the shared ones.

  tools/py tools/dev/sync_skills.py           write .claude/skills/ from .agents/skills/
  tools/py tools/dev/sync_skills.py --check   exit 1 if the copy is stale (release_audit.py runs this)

`.agents/skills/<name>/` is the source: Google Antigravity (and other agents that follow the `.agents/` convention) read
it there. Claude Code reads skills only from `.claude/skills/`, so that folder is a generated copy: every file byte for
byte, except that SKILL.md gets one comment line after its front matter saying where to edit. Never edit the copy.
"""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / ".agents" / "skills"
DST = ROOT / ".claude" / "skills"


def note(name: str) -> str:
    return f"<!-- generated from .agents/skills/{name}/ by tools/dev/sync_skills.py: edit the source, then re-run it -->\n"


def rendered(src: Path, name: str) -> bytes:
    data = src.read_bytes()
    if src.name != "SKILL.md":
        return data
    text = data.decode("utf-8")
    parts = text.split("---\n", 2)  # "", front matter, body
    if len(parts) < 3 or parts[0] != "":
        return data
    return f"---\n{parts[1]}---\n{note(name)}{parts[2]}".encode("utf-8")


def expected() -> dict[Path, bytes]:
    out = {}
    for f in sorted(SRC.rglob("*")):
        if f.is_file():
            rel = f.relative_to(SRC)
            out[DST / rel] = rendered(f, rel.parts[0])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    want = expected()
    have = {f for f in DST.rglob("*") if f.is_file()} if DST.exists() else set()
    stale = sorted(str(p.relative_to(ROOT)) for p, b in want.items() if not p.exists() or p.read_bytes() != b)
    extra = sorted(str(p.relative_to(ROOT)) for p in have - set(want))
    if a.check:
        for p in stale:
            print(f"stale: {p}")
        for p in extra:
            print(f"not in .agents/skills: {p}")
        return 1 if stale or extra else 0
    if DST.exists():
        shutil.rmtree(DST)
    for p, b in want.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
    print(f"{len(want)} file(s): .agents/skills -> .claude/skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())
