#!/usr/bin/env bash

set -euo pipefail

STATE_ROOT="${MYHACKS_STATE_ROOT:-$HOME/.myhacks}"
DATA_DIR="${MYHACKS_DATA_DIR:-$STATE_ROOT/data}"
MEMORY_DIR="${MYHACKS_MEMORY_DIR:-$STATE_ROOT/memory}"
LOG_DIR="${MYHACKS_LOG_DIR:-$STATE_ROOT/logs}"
WORKSPACE_DIR="${MYHACKS_WORKSPACE_DIR:-$STATE_ROOT/workspace}"
RECORDS_DIR="${MYHACKS_RECORDS_DIR:-$STATE_ROOT/records}"

mkdir -p "$DATA_DIR" "$MEMORY_DIR" "$LOG_DIR" "$WORKSPACE_DIR"
mkdir -p "$WORKSPACE_DIR/panels"

for file in MAINMEMORY.md SHAREDMEMORY.md PRIVATE_PROFILE.md PREFERENCES.md DECISIONS.md RELATIONSHIPS.md PLACES.md TASK_PATTERNS.md DO_NOT_DO.md; do
  if [[ ! -f "$MEMORY_DIR/$file" ]]; then
    printf '# %s\n\n' "${file%.md}" > "$MEMORY_DIR/$file"
  fi
done

if [[ ! -f ".env.local" ]]; then
  cp .env.example .env.local
fi

cat > .env.local <<EOF
MYHACKS_STATE_ROOT=$STATE_ROOT
MYHACKS_DATA_DIR=$DATA_DIR
MYHACKS_MEMORY_DIR=$MEMORY_DIR
MYHACKS_LOG_DIR=$LOG_DIR
MYHACKS_WORKSPACE_DIR=$WORKSPACE_DIR
MYHACKS_RECORDS_DIR=$RECORDS_DIR
MYHACKS_SAFE_MODE=true
MYHACKS_ALLOWED_ROOT=.
MYHACKS_LANGUAGE=it
MYHACKS_BROWSER_MODE=mock
MYHACKS_GMAIL_MODE=draft
MYHACKS_CALENDAR_MODE=draft
MYHACKS_DRIVE_MODE=mock_local
MYHACKS_TELEGRAM_MODE=mock
EOF

if [[ ! -f "$STATE_ROOT/CONSTITUTION.local.md" ]]; then
  cat > "$STATE_ROOT/CONSTITUTION.local.md" <<'EOF'
# Local Constitution Overlay

## Identity

Describe the local operator identity here.

## Mission

Describe the local mission and priorities here.

## Constraints

- Keep all personal data local.
- Never commit this file.
EOF
fi

echo "Bootstrap completato."
echo "State root: $STATE_ROOT"
echo "Markdown memory: $MEMORY_DIR"
echo "Markdown records: $RECORDS_DIR"
echo "Local env: $(pwd)/.env.local"
echo "Local constitution: $STATE_ROOT/CONSTITUTION.local.md"
