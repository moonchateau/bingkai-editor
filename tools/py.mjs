#!/usr/bin/env node
// tools/py for npm scripts: npm runs scripts through cmd.exe on Windows, which cannot run the bash launcher.
// Same rule: the project venv (tools/.venv) when it exists, else the system python, always isolated mode (-I).
//   node tools/py.mjs tools/edit/status.py <slug>
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const venv = [join(here, ".venv", "bin", "python"), join(here, ".venv", "Scripts", "python.exe")].find(existsSync);
const candidates = venv ? [venv] : process.platform === "win32" ? ["python", "py", "python3"] : ["python3", "python"];
for (const py of candidates) {
  const r = spawnSync(py, ["-I", ...process.argv.slice(2)], { stdio: "inherit" });
  if (r.error && r.error.code === "ENOENT") continue;
  process.exit(r.status ?? 1);
}
console.error("no Python found: run `bash tools/setup.sh` (Git Bash on Windows)");
process.exit(1);
