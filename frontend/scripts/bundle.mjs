// Builds the web interface as static files and copies them into the Python package
// (backend/hawcrypt_community/web), so `hawcrypt-community serve` runs the whole app in one process.
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const out = join(root, "out");
const target = join(root, "..", "backend", "hawcrypt_community", "web");

rmSync(out, { recursive: true, force: true });
const build = spawnSync("npx next build", {
  cwd: root, stdio: "inherit", shell: true,
  env: { ...process.env, HAWCRYPT_STATIC_EXPORT: "1", NEXT_TELEMETRY_DISABLED: "1" },
});
if (build.status !== 0) process.exit(build.status ?? 1);
if (!existsSync(join(out, "index.html"))) {
  console.error("Static export did not produce out/index.html");
  process.exit(1);
}
rmSync(target, { recursive: true, force: true });
cpSync(out, target, { recursive: true });
console.log(`Web interface copied to ${target}`);
