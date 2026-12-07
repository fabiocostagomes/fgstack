#!/usr/bin/env bash
set -euo pipefail

# install.sh — Symlink fgstack skills, local routing, and optional global instructions.
# Usage:
#   ./scripts/install.sh              Install/update symlinks
#   ./scripts/install.sh --dry-run    Preview changes without modifying filesystem
#   ./scripts/install.sh --check      Verify symlinks, routing, and global instructions
#   ./scripts/install.sh --uninstall  Remove symlinks pointing into this repo

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd -P)"
SKILLS_SRC="${REPO_ROOT}/skills"
LOCAL_ROUTING="${REPO_ROOT}/local/routing.local.md"
GLOBAL_INSTRUCTIONS="${REPO_ROOT}/local/global-instructions.md"
CURSOR_MDC="${REPO_ROOT}/local/fgstack-routing.mdc"
CURSOR_RULE_DEST="${HOME}/.cursor/rules/fgstack-routing.mdc"

AGENTS_SKILLS_DIR="${HOME}/.agents/skills"
CLAUDE_SKILLS_DIR="${HOME}/.claude/skills"
CODEX_SKILLS_DIR="${HOME}/.codex/skills"
ROUTING_DEST="${HOME}/.config/fgstack/routing.md"

MODE="install"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run)   MODE="dry-run" ;;
    --check)     MODE="check" ;;
    --uninstall) MODE="uninstall" ;;
    -h|--help)
      sed -n '3,9p' "$0" | sed 's/^# \{0,1\}//'
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
  shift
done

status=0

log()  { printf '%s\n' "$*"; }
warn() { printf 'WARN: %s\n' "$*" >&2; }

resolve_link_target() {
  local link_path="$1"
  python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$link_path"
}

is_managed_link() {
  local link_path="$1"
  [[ -L "$link_path" ]] || return 1
  local resolved raw
  resolved="$(resolve_link_target "$link_path")"
  raw="$(readlink "$link_path")"
  [[ "$resolved" == "${REPO_ROOT}/"* || "$raw" == "${REPO_ROOT}/"* ]]
}

link_one() {
  local src="$1"
  local dst="$2"
  local dst_dir expected
  dst_dir="$(dirname "$dst")"
  expected="$(resolve_link_target "$src")"

  if [[ "$MODE" == "check" ]]; then
    if [[ -L "$dst" ]]; then
      local resolved
      resolved="$(resolve_link_target "$dst")"
      if [[ "$resolved" == "$expected" ]]; then
        log "OK   $dst -> $resolved"
      else
        warn "MISMATCH $dst -> $resolved (expected $expected)"
        status=1
      fi
    elif [[ -e "$dst" ]]; then
      warn "CONFLICT $dst exists and is not a symlink"
      status=1
    else
      warn "MISSING  $dst"
      status=1
    fi
    return 0
  fi

  if [[ "$MODE" == "uninstall" ]]; then
    if is_managed_link "$dst"; then
      log "RM   $dst"
      rm "$dst"
    elif [[ -L "$dst" ]]; then
      log "SKIP $dst (points outside fgstack)"
    fi
    return 0
  fi

  if [[ -e "$dst" && ! -L "$dst" ]]; then
    warn "SKIP $dst (exists and is not a symlink; move or remove it manually)"
    status=1
    return 0
  fi

  if [[ -L "$dst" ]]; then
    local current
    current="$(readlink "$dst")"
    if [[ "$current" == "$src" ]]; then
      log "OK   $dst (already linked)"
      return 0
    fi
  fi

  if [[ "$MODE" == "dry-run" ]]; then
    log "PLAN $dst -> $src"
    return 0
  fi

  mkdir -p "$dst_dir"
  ln -sfn "$src" "$dst"
  log "LINK $dst -> $src"
}

render_cursor_mdc() {
  local dest="$1"
  {
    printf '%s\n' "---"
    printf '%s\n' "description: Load fgstack local routing and build guardrails"
    printf '%s\n' "alwaysApply: true"
    printf '%s\n' "---"
    printf '\n'
    cat "$GLOBAL_INSTRUCTIONS"
  } > "$dest"
}

sync_cursor_mdc() {
  local tmp
  if [[ "$MODE" == "dry-run" ]]; then
    log "PLAN write ${CURSOR_MDC} (Cursor MDC frontmatter + local/global-instructions.md)"
    return 0
  fi

  tmp="$(mktemp)"
  render_cursor_mdc "$tmp"
  if [[ "$MODE" == "check" ]]; then
    if [[ ! -f "$CURSOR_MDC" ]]; then
      warn "MISSING  ${CURSOR_MDC}"
      status=1
    elif ! cmp -s "$tmp" "$CURSOR_MDC"; then
      warn "STALE ${CURSOR_MDC} (content does not match local/global-instructions.md)"
      status=1
    else
      log "OK   ${CURSOR_MDC} (content matches)"
    fi
    rm -f "$tmp"
    return 0
  fi

  if [[ -f "$CURSOR_MDC" ]] && cmp -s "$tmp" "$CURSOR_MDC"; then
    rm -f "$tmp"
    log "OK   ${CURSOR_MDC} (up to date)"
    return 0
  fi
  mv "$tmp" "$CURSOR_MDC"
  log "WROTE ${CURSOR_MDC}"
}

link_global_instructions() {
  link_one "$GLOBAL_INSTRUCTIONS" "${HOME}/.claude/CLAUDE.md"
  link_one "$GLOBAL_INSTRUCTIONS" "${HOME}/.codex/AGENTS.md"
  link_one "$GLOBAL_INSTRUCTIONS" "${HOME}/.gemini/GEMINI.md"
  link_one "$GLOBAL_INSTRUCTIONS" "${HOME}/.config/opencode/AGENTS.md"
}

install_global_instructions() {
  if [[ "$MODE" == "uninstall" ]]; then
    link_global_instructions
    link_one "$CURSOR_MDC" "$CURSOR_RULE_DEST"
    return 0
  fi

  if [[ ! -f "$GLOBAL_INSTRUCTIONS" ]]; then
    if [[ "$MODE" == "check" ]]; then
      log "INFO Global harness instructions not configured (${GLOBAL_INSTRUCTIONS} missing; optional)"
    else
      log "INFO Skipping global instruction links: copy global-instructions.example.md to local/global-instructions.md"
    fi
    return 0
  fi

  link_global_instructions
  sync_cursor_mdc
  link_one "$CURSOR_MDC" "$CURSOR_RULE_DEST"
}

if [[ ! -d "$SKILLS_SRC" ]]; then
  echo "Error: skills directory not found at $SKILLS_SRC" >&2
  exit 1
fi

skill_count=0
for skill_dir in "${SKILLS_SRC}"/*; do
  [[ -d "$skill_dir" && -f "${skill_dir}/SKILL.md" ]] || continue
  skill_name="$(basename "$skill_dir")"
  skill_count=$((skill_count + 1))

  agents_link="${AGENTS_SKILLS_DIR}/${skill_name}"
  if [[ "$MODE" == "uninstall" ]]; then
    link_one "$agents_link" "${CLAUDE_SKILLS_DIR}/${skill_name}"
    link_one "$agents_link" "${CODEX_SKILLS_DIR}/${skill_name}"
    link_one "$skill_dir" "$agents_link"
  else
    link_one "$skill_dir" "$agents_link"
    link_one "$agents_link" "${CLAUDE_SKILLS_DIR}/${skill_name}"
    link_one "$agents_link" "${CODEX_SKILLS_DIR}/${skill_name}"
  fi
done

if [[ "$skill_count" -eq 0 ]]; then
  warn "No skills found under ${SKILLS_SRC}"
  exit 1
fi

# Link local private routing config if present
if [[ "$MODE" == "uninstall" ]]; then
  link_one "$LOCAL_ROUTING" "$ROUTING_DEST"
elif [[ -f "$LOCAL_ROUTING" ]]; then
  link_one "$LOCAL_ROUTING" "$ROUTING_DEST"
else
  if [[ "$MODE" == "check" ]]; then
    log "INFO Local routing not configured yet (${LOCAL_ROUTING} missing; optional)"
  else
    log "INFO Skipping routing link: copy routing.example.md to local/routing.local.md to enable local profiles"
  fi
fi

install_global_instructions

# Check executable bit on helper scripts
pr_wait="${SKILLS_SRC}/babysit-pr/scripts/pr-wait"
if [[ -f "$pr_wait" ]]; then
  if [[ "$MODE" == "install" && ! -x "$pr_wait" ]]; then
    chmod +x "$pr_wait"
    log "CHMOD +x $pr_wait"
  elif [[ "$MODE" == "check" && ! -x "$pr_wait" ]]; then
    warn "NOT EXECUTABLE $pr_wait"
    status=1
  fi
fi

if [[ "$MODE" == "check" ]]; then
  if [[ "$status" -eq 0 ]]; then
    log "All ${skill_count} fgstack skills verified."
  else
    warn "Verification finished with issues."
  fi
elif [[ "$MODE" == "install" ]]; then
  log "Installed ${skill_count} fgstack skills."
elif [[ "$MODE" == "uninstall" ]]; then
  log "Uninstalled managed fgstack symlinks."
fi

exit "$status"
