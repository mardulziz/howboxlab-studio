#!/usr/bin/env bash
# 2-Way Sync Helper for macOS (run: bash _sync/SYNC_MAC.sh pull  OR  bash _sync/SYNC_MAC.sh push "commit msg")
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CHANNEL_DIR="$(dirname "$ROOT")"
SKILLS_DIR="$HOME/.gemini/config/skills"
SKILLS=(motlab motlab-assets shortform-visual-craft youtube-api-setup blender-animation blender-camera-cinematography blender-lighting threejs-animation threejs-postprocessing)

cd "$ROOT"
CMD="${1:-pull}"

if [ "$CMD" = "pull" ]; then
  git pull --rebase
  cp -f _sync/CHANNEL_GEMINI.md "$CHANNEL_DIR/GEMINI.md"
  for s in "${SKILLS[@]}"; do
    [ -d "_sync/skills/$s" ] && rm -rf "$SKILLS_DIR/$s" && cp -R "_sync/skills/$s" "$SKILLS_DIR/$s"
  done
  echo "Synced Mac <- GitHub (GEMINI.md + Global Skills + Code + Feedback updated!)"
elif [ "$CMD" = "push" ]; then
  MSG="${2:-Sync update from Mac}"
  cp -f "$CHANNEL_DIR/GEMINI.md" _sync/CHANNEL_GEMINI.md
  for s in "${SKILLS[@]}"; do
    [ -d "$SKILLS_DIR/$s" ] && rm -rf "_sync/skills/$s" && cp -R "$SKILLS_DIR/$s" "_sync/skills/$s"
  done
  git add -A
  git commit -m "$MSG" || echo "Nothing new to commit."
  git push
  echo "Synced Mac -> GitHub!"
else
  echo "Usage: bash _sync/SYNC_MAC.sh [pull|push] [commit message]"
fi
