#!/usr/bin/env node
// The same installer runs directly from Python. Never interpolate shell arguments.
const { spawnSync } = require("node:child_process");
const { join } = require("node:path");
const result = spawnSync(
  "python3",
  ["-IB", join(__dirname, "..", "install.py"), ...process.argv.slice(2)],
  { stdio: "inherit" }
);
if (result.error) {
  console.error("Could not start Python 3.11+. Check your PATH.", result.error.message);
}
process.exitCode = result.status ?? (result.signal === "SIGINT" ? 130 : 1);
