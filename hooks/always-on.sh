#!/usr/bin/env sh
# SessionStart hook: injects the full candyman ruleset when the user has
# opted in by creating $CLAUDE_CONFIG_DIR/.candyman-always (default ~/.claude).
# When CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1 strips CLAUDE_CONFIG_DIR, checks the
# parent of /plugins/cache/ before falling back to ~/.claude.
# Never blocks session start: any failure exits 0.
#
# POSIX fallback for environments where the default Node hook cannot run. It
# works with sh on macOS/Linux and Git Bash on Windows without a Node install.

# Resolve the script directory cleanly so SKILL.md and cache-parent lookup work
# even if $0 is a relative path.
script_dir=$(cd -- "$(dirname -- "$0")" 2>/dev/null && pwd) || exit 0

if [ -n "$CLAUDE_CONFIG_DIR" ]; then
  flag_path="$CLAUDE_CONFIG_DIR/.candyman-always"
else
  flag_path="$HOME/.claude/.candyman-always"
  if [ -z "$PLUGIN_ROOT" ] || [ -n "$CLAUDE_PLUGIN_ROOT" ]; then
    case "$script_dir" in
      */plugins/cache/*)
        cache_root="${script_dir%%/plugins/cache/*}"
        if [ -n "$cache_root" ] && [ -f "$cache_root/.candyman-always" ]; then
          flag_path="$cache_root/.candyman-always"
        fi
        ;;
    esac
  fi
fi

# Only fire when the user has opted in.
[ -f "$flag_path" ] || exit 0

skill_path="$script_dir/../skills/candyman/SKILL.md"
[ -f "$skill_path" ] || exit 0

# Strip a leading YAML frontmatter block (--- ... --- at the very top of file).
# An unterminated fence is not frontmatter, so the whole file is kept unless the
# closing delimiter exists (two passes; matches the Node and PowerShell hooks).
body=$(awk '
  NR == FNR {
    if (NR == 1 && $0 ~ /^---[[:space:]]*$/) { in_fm = 1; next }
    if (in_fm && $0 ~ /^---[[:space:]]*$/)   { in_fm = 0; closed = 1 }
    next
  }
  FNR == 1 { strip = closed }
  strip && FNR == 1 && $0 ~ /^---[[:space:]]*$/ { skipping = 1; next }
  skipping && $0 ~ /^---[[:space:]]*$/          { skipping = 0; next }
  !skipping { print }
' "$skill_path" "$skill_path") || exit 0

skill_dir=$(cd "$(dirname "$skill_path")" && pwd -P) || exit 0
# -l expands Windows 8.3 short names (RUNNER~1) to match the Node and
# PowerShell hooks.
if command -v cygpath >/dev/null 2>&1; then
  skill_dir=$(cygpath -m -l "$skill_dir")
fi

printf 'CANDYMAN MODE ACTIVE (always-on). The ruleset below applies to every response. "stop candyman mode" turns it off for this session; delete %s to turn always-on off for good. Skill directory: %s\n\n%s\n' \
  "$flag_path" "$skill_dir" "$body"
