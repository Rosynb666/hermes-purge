#!/usr/bin/env bash
set -euo pipefail

PLUGIN_NAME="persona-kernel"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
WITH_SOUL=0
HERMES_BIN="${HERMES_BIN:-}"

usage() {
  cat <<'EOF'
Usage: ./install.sh [--with-soul]

Installs the persona-kernel plugin into $HERMES_HOME/plugins/persona-kernel
(default: ~/.hermes) and enables it.

  --with-soul   Also back up $HERMES_HOME/SOUL.md and replace it with kernel.md.
                Without this flag SOUL.md is left untouched.

Environment:
  HERMES_HOME   Hermes agent home (default: ~/.hermes)
  HERMES_BIN    Path to the hermes CLI (auto-detected when omitted)
EOF
}

for arg in "$@"; do
  case "$arg" in
    --with-soul) WITH_SOUL=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "install.sh: unknown option: $arg" >&2; usage >&2; exit 2 ;;
  esac
done

if [ -z "$HERMES_BIN" ]; then
  if command -v hermes >/dev/null 2>&1; then
    HERMES_BIN="$(command -v hermes)"
  elif [ -x "$HOME/.local/bin/hermes" ]; then
    HERMES_BIN="$HOME/.local/bin/hermes"
  fi
fi

mkdir -p "$HERMES_HOME/plugins"
DEST="$HERMES_HOME/plugins/$PLUGIN_NAME"

if [ -e "$DEST" ]; then
  BACKUP="${DEST}.bak.$(date +%Y%m%d-%H%M%S)"
  mv "$DEST" "$BACKUP"
  echo "backed up existing plugin  -> $BACKUP"
fi

mkdir -p "$DEST"
for f in plugin.yaml __init__.py kernel.md; do
  cp "$SCRIPT_DIR/$f" "$DEST/$f"
done
rm -rf "$DEST/__pycache__"
echo "installed plugin           -> $DEST"

if [ "$WITH_SOUL" = "1" ]; then
  if [ -f "$HERMES_HOME/SOUL.md" ]; then
    SOUL_BACKUP="$HERMES_HOME/SOUL.md.bak.$(date +%Y%m%d-%H%M%S)"
    cp "$HERMES_HOME/SOUL.md" "$SOUL_BACKUP"
    echo "backed up existing SOUL.md -> $SOUL_BACKUP"
  fi
  cp "$SCRIPT_DIR/kernel.md" "$HERMES_HOME/SOUL.md"
  echo "installed SOUL.md          -> $HERMES_HOME/SOUL.md"
fi

export HERMES_HOME
if [ -n "$HERMES_BIN" ] && [ -x "$HERMES_BIN" ]; then
  "$HERMES_BIN" plugins enable "$PLUGIN_NAME" --no-allow-tool-override
  echo "enabled plugin             -> $PLUGIN_NAME"
else
  echo "Hermes CLI not found; add '$PLUGIN_NAME' to plugins.enabled in $HERMES_HOME/config.yaml." >&2
fi

cat <<EOF

Done. Next:
  1. Restart Hermes / the gateway:  hermes gateway restart
  2. New session check:             /persona-kernel
  3. Mode switch:                   /persona-kernel replace   (or append / off)
  4. Log check:                     grep 'persona-kernel.core' "$HERMES_HOME/logs/agent.log"

Default mode is append: the kernel is added to the final system prompt without
removing Hermes tool guidance, memory, skills, or context files. 'replace'
swaps the whole final system message for the kernel; 'off' stops injection.
EOF
