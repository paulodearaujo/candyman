// SessionStart hook: injects the full candyman ruleset when the user has
// opted in by creating a .candyman-always flag. Claude Code and Codex
// look in $CLAUDE_CONFIG_DIR (default ~/.claude); Copilot sessions (VS Code,
// Copilot CLI) pass CANDYMAN_CLIENT=copilot and look in $COPILOT_HOME
// (default ~/.copilot). When CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1 strips
// CLAUDE_CONFIG_DIR in Claude Code, fall back to the parent directory of
// /plugins/cache/ before ~/.claude. Never blocks session start: any failure
// exits 0.
//
// Runs under Node so it works on macOS, Linux, and Windows. The shared
// launcher of each harness starts this module from the plugin-root
// environment rather than relying on platform-specific shell expansion for
// the script path. Native sh and PowerShell implementations remain available
// as fallbacks.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

function resolveFlagPath(scriptDir) {
  if (process.env.CANDYMAN_CLIENT === "copilot") {
    const copilotDir =
      process.env.COPILOT_HOME || path.join(os.homedir(), ".copilot");
    return path.join(copilotDir, ".candyman-always");
  }

  if (process.env.CLAUDE_CONFIG_DIR) {
    return path.join(process.env.CLAUDE_CONFIG_DIR, ".candyman-always");
  }

  const isCodexOnly =
    Boolean(process.env.PLUGIN_ROOT) && !process.env.CLAUDE_PLUGIN_ROOT;
  if (!isCodexOnly) {
    const marker = `${path.sep}plugins${path.sep}cache${path.sep}`;
    const index = scriptDir.indexOf(marker);
    if (index > 0) {
      const cacheFlag = path.join(
        scriptDir.slice(0, index),
        ".candyman-always",
      );
      if (fs.existsSync(cacheFlag)) return cacheFlag;
    }
  }

  return path.join(os.homedir(), ".claude", ".candyman-always");
}

try {
  // Resolve SKILL.md relative to this script's own location, not a trusted env var.
  const scriptDir = path.dirname(fileURLToPath(import.meta.url));
  const flagPath = resolveFlagPath(scriptDir);

  // Only fire when the user has opted in.
  if (!fs.existsSync(flagPath)) process.exit(0);

  const skillDir = path.join(scriptDir, "..", "skills", "candyman");
  const skillPath = path.join(skillDir, "SKILL.md");
  if (!fs.existsSync(skillPath)) process.exit(0);

  // Strip a leading YAML frontmatter block (--- ... --- at the very top of file).
  const body = fs
    .readFileSync(skillPath, "utf8")
    .replace(
      /^---[^\S\r\n]*\r?\n[\s\S]*?\r?\n---[^\S\r\n]*(?:\r?\n|$)/,
      "",
    )
    .replace(/(?:\r?\n)+$/, "");

  // The native realpath also expands Windows 8.3 short names (RUNNER~1), like
  // the sh (cygpath -l) and PowerShell (GetFullPath) hooks, so every runtime
  // reports the same canonical directory.
  const text =
    "CANDYMAN MODE ACTIVE (always-on). The ruleset below applies to every response. " +
    '"stop candyman mode" turns it off for this session; ' +
    `delete ${flagPath} to turn always-on off for good. Skill directory: ${fs.realpathSync.native(skillDir)}\n\n${body}\n`;

  // Copilot only consumes a JSON object with additionalContext from a
  // sessionStart hook and ignores plain stdout; Claude Code and Codex take the
  // plain text as context.
  process.stdout.write(
    process.env.CANDYMAN_CLIENT === "copilot"
      ? `${JSON.stringify({ additionalContext: text })}\n`
      : text,
  );
} catch {
  // Never block session start.
  process.exit(0);
}
