// Wrangler custom build hook. Keeps Flask's dependencies isolated from the
// deployment assets and works with both Linux CI and local Windows Python.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
const windows = process.platform === "win32";
const python = windows ? "python" : "python3";
const venv = ".venv-cloudflare";
const interpreter = join(venv, windows ? "Scripts/python.exe" : "bin/python");
function run(command, args) {
  const result = spawnSync(command, args, { stdio: "inherit" });
  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status || 1);
}
if (!existsSync(interpreter)) run(python, ["-m", "venv", venv]);
run(interpreter, ["-m", "pip", "install", "-r", "requirements-cloudflare.txt"]);
run(interpreter, ["scripts/build_cloudflare.py"]);
