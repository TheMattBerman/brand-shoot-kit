#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_NAME="brand-shoot-kit"
TARGET_BASE="${HOME}/.claude/skills"
CODEX=0
DRY_RUN=0

usage() {
  cat <<USAGE
Usage: $0 [--target PATH] [--dry-run] [--help]

Install ${SKILL_NAME} into a local agent skills directory.
Works with any agent that reads SKILL.md skills (Claude Code, Cowork, Codex, ...).

Options:
  --target PATH   Base directory where the skill folder is installed (default: ${TARGET_BASE})
  --codex         Also install into \${CODEX_HOME:-~/.codex}/skills
  --dry-run       Show actions without copying files
  --help          Show this help
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET_BASE="$2"
      shift 2
      ;;
    --codex)
      CODEX=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    *)
      echo "Unknown arg: $1" >&2
      usage
      exit 1
      ;;
  esac
done

TARGETS=("${TARGET_BASE%/}")
if [[ "$CODEX" -eq 1 ]]; then
  TARGETS+=("${CODEX_HOME:-${HOME}/.codex}/skills")
fi

for BASE in "${TARGETS[@]}"; do
  TARGET_DIR="${BASE}/${SKILL_NAME}"
  echo "Installing to: ${TARGET_DIR}"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] mkdir -p '${BASE}'"
    echo "[dry-run] rsync -a --delete '${SCRIPT_DIR}/' '${TARGET_DIR}/'"
    continue
  fi

  mkdir -p "$BASE"
  if command -v rsync >/dev/null 2>&1; then
    rsync -a --delete \
      --exclude '.git/' \
      --exclude 'output/' \
      --exclude '__pycache__/' \
      "$SCRIPT_DIR/" "$TARGET_DIR/"
  else
    rm -rf "$TARGET_DIR"
    mkdir -p "$TARGET_DIR"
    cp -R "$SCRIPT_DIR"/. "$TARGET_DIR"/
    rm -rf "$TARGET_DIR/.git" "$TARGET_DIR/output"
  fi
  echo "Install complete: ${TARGET_DIR}"
done
