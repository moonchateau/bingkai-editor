#!/usr/bin/env bash
# The whole pipeline on generated footage (tools/dev/make_test_footage.py): new project -> transcribe -> rough cut
# (checks the retakes and the chatter are gone) -> storyboard -> validate -> publish (draft) -> one rendered still.
# Takes a few minutes the first time (the whisper base.en model downloads, ~150 MB). Leaves video-projects/smoke-test/
# (git-ignored) and out/smoke-test-1.5s.png to look at.
#   bash tools/dev/smoke_test.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
SLUG=smoke-test
rm -rf "video-projects/$SLUG" "public/projects/$SLUG"
tools/py tools/dev/make_test_footage.py out/smoke
tools/py tools/edit/new_project.py "$SLUG" --video out/smoke/raw.mp4 --script out/smoke/script.md --lang en --title "Smoke test" >/dev/null
tools/py tools/edit/transcribe.py "$SLUG" --model base.en
tools/py tools/edit/rough_cut.py "$SLUG"
tools/py - "$SLUG" <<'EOF'
import json, re, sys
slug = sys.argv[1]
t = open(f"video-projects/{slug}/TIMELINE.md", encoding="utf-8").read().lower()
e = json.load(open(f"video-projects/{slug}/edit.json"))
dur = sum(s["out"] - s["in"] for s in e["segments"])
bad = [w for w in ("recording", "houses", "try that again", "was that okay") if w in t]
assert not bad, f"rough cut kept {bad}"
assert len(re.findall(r"\bwages have barely\b", t)) == 1, "the false start 'but wages have barely' was kept"
assert 11 < dur < 21, f"edited length {dur:.1f} s is outside 11-21 s"
print(f"rough cut ok: {dur:.1f} s kept, retakes and chatter removed")
EOF
cat > "video-projects/$SLUG/storyboard.json" <<'EOF'
{
  "$schema": "../../src/studio/storyboard.schema.json",
  "version": 2, "title": "Smoke test", "fps": 30, "look": "voxEarworm",
  "aroll": { "face": { "x": 0.5, "y": 0.3 } },
  "scenes": [
    { "id": "wages", "recipe": "KeywordCut", "start": { "word": "wages", "ctx": "but wages have" },
      "end": { "word": "money", "edge": "end" }, "props": { "word": "WAGES" },
      "events": [{ "id": "pop", "at": { "word": "wages", "kind": "pop" } }] }
  ],
  "overlays": [
    { "id": "doubled", "recipe": "KeywordPop", "start": { "word": "doubled", "kind": "text" },
      "end": { "word": "years", "edge": "end", "offset": 6 }, "props": { "text": "RENT x2", "side": "right" } }
  ],
  "sfx": [{ "src": "whoosh", "at": { "word": "wages", "ctx": "but wages have", "kind": "phrase" } }]
}
EOF
tools/py tools/edit/validate.py "$SLUG" -q
tools/py tools/edit/publish.py "$SLUG" --draft
tools/py tools/edit/render.py "$SLUG" --still 1.5
echo "smoke test passed: out/$SLUG-1.5s.png"
