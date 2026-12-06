import type { NextConfig } from "next";
import path from "node:path";
import { fileURLToPath } from "node:url";

const frontendRoot = path.dirname(fileURLToPath(import.meta.url));

const nextConfig: NextConfig = {
  output: "standalone",
  // Root AGENTS.md is the single agent source of truth; do not regenerate src/frontend/AGENTS.md.
  agentRules: false,
  // Keep tracing / Turbopack rooted on this package (repo has a parent lockfile).
  outputFileTracingRoot: frontendRoot,
  turbopack: {
    root: frontendRoot,
  },
};

export default nextConfig;
