#!/usr/bin/env bash
# Builds the ChatGPT/Codex plugin ZIP for upload in the OpenAI Plugins dashboard.
# Skills come from the Claude plugin folder so both directories ship the same skill.
set -euo pipefail

PLUGIN="${1:-sketchy}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OPENAI_DIR="$ROOT/openai/$PLUGIN"
SKILLS_DIR="$ROOT/plugins/$PLUGIN/skills"
MANIFEST="$OPENAI_DIR/.codex-plugin/plugin.json"

VERSION="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$MANIFEST")"
OUT="$ROOT/dist/$PLUGIN-openai-$VERSION.zip"

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

cp -R "$OPENAI_DIR/." "$STAGE/"
cp -R "$SKILLS_DIR" "$STAGE/skills"
find "$STAGE" -name .DS_Store -delete

mkdir -p "$ROOT/dist"
rm -f "$OUT"
(cd "$STAGE" && zip -qrX "$OUT" .)

echo "Built $OUT"
