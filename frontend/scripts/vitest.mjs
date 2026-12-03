// Runs Vitest with a normalised working directory.
//
// On Windows, a lowercase drive letter in the working directory (VS Code and Git Bash terminals often start in
// "c:\...") makes Vitest load its own runtime twice, and every test file fails with
// "Cannot read properties of undefined (reading 'config')". Vitest resolves paths before it reads vite.config.ts,
// so the fix has to happen here, before Vitest starts.
import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";

const cwd = process.cwd();
const fixed = process.platform === "win32" && /^[a-z]:/.test(cwd) ? cwd[0].toUpperCase() + cwd.slice(1) : cwd;
const require = createRequire(join(fixed, "package.json"));
const bin = join(dirname(require.resolve("vitest/package.json")), "vitest.mjs");

const r = spawnSync(process.execPath, [bin, ...process.argv.slice(2)], { cwd: fixed, stdio: "inherit" });
process.exit(r.status ?? 1);
