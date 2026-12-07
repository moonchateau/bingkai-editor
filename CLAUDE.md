# Bingkai editor: talking-head videos in the Vox style

Editing tool for a long-form talking-head YouTube channel: the user's raw landscape recording + their script → a cut,
then text, cutaways, B-roll, inserted clips, illustrations, overlays, music and SFX in the Vox look (Remotion kit +
Python tools). Built on the vox-style-animation kit; its evidence (`analysis/`) stays upstream.

- **Editing a video (raw recording + script, re-cuts, graphics, "where are we") → the `talking-head-edit` skill**
  (`.claude/skills/talking-head-edit/SKILL.md`). Finding or adding assets → **`vox-assets`**.
- Where a project stands: `tools/py tools/edit/status.py [<slug>]`. User guide: `GETTING_STARTED.md`.
- Start of a session: `tools/py tools/doctor.py --quick`; if it is not ready, `bash tools/setup.sh` (idempotent).
- Rules: `docs/style-guide/16-talking-head.md` (editing: pacing, which graphic for which line, cuts, sound),
  `14-production-pipeline.md` (files, commands, anchors, recipes, overlays, validator), the look in 01–13 and 15
  (`voxEarworm` default; `voxScrapbook` doc 15; `voxLight` partly built). Block pages: `examples/blocks/<name>.md`.
- Code conventions: `src/CONVENTIONS.md` (12 drawings/s clock, design px, deterministic random, tokens first). The
  Python resolver mirror `tools/edit/storyboard.py` must stay in step with `src/studio/resolve.ts`.
- **The model:** `edit.json` = the cut (segments in source seconds; inserted clips); `storyboard.json` v2 = cutaway
  `scenes` (the speaker fills every gap), `overlays`, `music`, `sfx`. Times are spoken words of the EDITED A-roll
  (`{word, ctx}` from `tools/edit/anchor.py`), segment ids or scene ids: never frames. `publish.py` conforms the A-roll
  (per-segment encode, cached) into `public/projects/<slug>/`; `render.py` renders the `Edit` composition.
- **Renders:** always through `tools/edit/render.py` or `tools/remotion-locked.sh` (one process at a time; concurrency
  from `tools/local.env`). To wait for a render started elsewhere: `tools/remotion-locked.sh --wait`. Never poll with
  `while pgrep -f "remotion render"`: the pattern matches the loop's own shell. Stop any background shell you no longer
  need before you report back.
- **Python:** always `tools/py <script>` (the project venv in isolated mode); npm scripts use `node tools/py.mjs`.
- **Windows:** run shell commands in Git Bash; `tools/edit/common.py bash()` finds Git's bash when called from cmd.
- **Assets:** git holds no media (one exception: the block GIFs in `examples/blocks/`, ≤ 2 MB each). The shared library
  is the catalog `public/assets/library/catalog.json`; files are fetched on demand (`tools/library/fetch.py`,
  `search.py`). Add entries only with `tools/library/add.py` (images PD/CC0; sound may be CC BY with an attribution line).
- **The user's material stays private and is never committed or published:** the raw recordings (outside the repo,
  pointed at by `project.json`), `video-projects/*/{media,cache,transcript,audio,assets}/`, `public/projects/`, `out/`,
  `reference/`, `public/_private/`. Before committing: `tools/py tools/dev/release_audit.py`.
- The script and the recording are the user's: never reword or reorder what they say; cut only what `EDIT_REPORT.md`
  justifies or the user asks. Never invent facts, numbers or quotes on screen; cite sources in `RESEARCH.md`.
- Never use news-agency photos; record every asset in `CREDITS.md`.
- Not affiliated with Vox Media: never put Vox's logos, wordmark, bug or series titles in output (`NOTICE.md`).
- Test the pipeline end to end: `bash tools/dev/smoke_test.sh`.
