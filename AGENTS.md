# Bingkai editor: talking-head videos in the Vox style

Editing tool for **Bingkai**, a long-form talking-head YouTube channel in Bahasa Indonesia: the user's raw landscape
recording + their script → a cut, then text, cutaways, B-roll, inserted clips, illustrations, overlays, music and SFX
in the Vox look (Remotion kit + Python tools). Built on the vox-style-animation kit; its evidence (`analysis/`) stays
upstream.

These instructions are shared by every coding agent: Claude Code reads them through `CLAUDE.md`, Google Antigravity
and other agents read this file directly. Skills live in `.agents/skills/` (`.claude/skills/` is a generated copy).

- **Channel:** scripts, on-screen text and transcription are Indonesian (`--lang id`, whisper `medium`); talk to the
  user in the language they write in. End card title `BINGKAI`.
- **Editing a video (raw recording + script, re-cuts, graphics, "where are we") → the `talking-head-edit` skill**
  (`.agents/skills/talking-head-edit/SKILL.md`): read it and follow it. Finding or adding assets → **`vox-assets`**
  (`.agents/skills/vox-assets/SKILL.md`). The user's checklist for a new video: `NEW_VIDEO.md`.
- Where a project stands: `tools/py tools/edit/status.py [<slug>]`. User guide: `GETTING_STARTED.md`.
- Start of a session: `tools/py tools/doctor.py --quick`; if it is not ready, `bash tools/setup.sh` (idempotent).
- Rules: `docs/style-guide/16-talking-head.md` (editing: pacing, which graphic for which line, cuts, sound, palettes
  and grounds §6), `14-production-pipeline.md` (files, commands, anchors, recipes, overlays, validator), the look in
  01–13 and 15 (`voxEarworm` default; `voxScrapbook` doc 15; `voxLight` partly built). Block pages:
  `examples/blocks/<name>.md`.
- Code conventions: `src/CONVENTIONS.md` (12 drawings/s clock, design px, deterministic random, tokens first). The
  Python resolver mirror `tools/edit/storyboard.py` must stay in step with `src/studio/resolve.ts`. Colours come from
  tokens: the Earworm accent family and ground inks are CSS variables set per video (`src/tokens/palettes.ts`).
- **The model:** `edit.json` = the cut (segments in source seconds; inserted clips); `storyboard.json` v2 = cutaway
  `scenes` (the speaker fills every gap), `overlays`, `music`, `sfx`, `palette`, `ground`. Times are spoken words of
  the EDITED A-roll (`{word, ctx}` from `tools/edit/anchor.py`), segment ids or scene ids: never frames. `publish.py`
  conforms the A-roll (per-segment encode, cached) into `public/projects/<slug>/`; `render.py` renders the `Edit`
  composition.
- **Renders:** always through `tools/edit/render.py` or `tools/remotion-locked.sh` (one process at a time; concurrency
  from `tools/local.env`). A final render of a 5-minute video takes about 40 minutes and a draft about 7: run them as
  background commands and wait for them to finish; do not start a second one. To wait for a render started elsewhere:
  `tools/remotion-locked.sh --wait`. Never poll with `while pgrep -f "remotion render"`: the pattern matches the
  loop's own shell. Never publish or render while another render runs (it rebuilds the folder that render reads).
  Stop any background command you no longer need before you report back.
- **Commands and shells:**
  - Python: always the project venv in isolated mode. In bash (Linux, macOS, Git Bash): `tools/py <script> …`. In
    PowerShell or cmd: `node tools/py.mjs <script> …` (same rules).
  - Shell scripts (`tools/setup.sh`, `tools/dev/smoke_test.sh`, `tools/remotion-locked.sh`) need bash. On Windows that
    is Git Bash: from PowerShell call it by its path, `& "C:\Program Files\Git\bin\bash.exe" tools/setup.sh`. A bare
    `bash` in PowerShell can start WSL instead, which sees a different machine. `tools/edit/common.py bash()` finds
    Git's bash by itself when Python calls a script.
  - Commands that read a file from stdin can hang: give them `</dev/null` in bash (or no pipeline input in
    PowerShell). Do not run recursive searches over `tools/.venv/` or `node_modules/`.
- **Assets:** git holds no media (one exception: the block GIFs in `examples/blocks/`, ≤ 2 MB each). The shared library
  is the catalog `public/assets/library/catalog.json`; files are fetched on demand (`tools/library/fetch.py`,
  `search.py`). Add entries only with `tools/library/add.py` (images PD/CC0; sound may be CC BY with an attribution
  line).
- **The user's material stays private and is never committed or published:** the raw recordings (outside the repo,
  pointed at by `project.json`), the whole `video-projects/` folder (git-ignored), `public/projects/`, `out/`,
  `reference/`, `public/_private/`. Before committing: `tools/py tools/dev/release_audit.py`. Commit and push only
  when the user asks.
- The script and the recording are the user's: never reword or reorder what they say; cut only what `EDIT_REPORT.md`
  justifies or the user asks. Never invent facts, numbers or quotes on screen; cite sources in `RESEARCH.md`.
- Never use news-agency photos; record every asset in `CREDITS.md`.
- Not affiliated with Vox Media: never put Vox's logos, wordmark, bug or series titles in output (`NOTICE.md`).
- **Editing a skill:** change `.agents/skills/<name>/`, then `tools/py tools/dev/sync_skills.py` (the audit fails on
  a stale copy).
- Test the pipeline end to end: `bash tools/dev/smoke_test.sh`.
