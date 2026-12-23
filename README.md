# Sketchy MCP plugins

Plugin packages that pair the Sketchy MCP server (`https://cortex-api.sketchy.com/mcp`) with skills for Claude and ChatGPT.

## Layout

| Path | Used by |
| --- | --- |
| `plugins/sketchy/` | Claude plugin bundle. Anthropic's directory reads it from GitHub (plugin path `plugins/sketchy`). Holds the skills for both directories. |
| `openai/sketchy/` | OpenAI-only files: `.codex-plugin/plugin.json`, `.mcp.json`, and the listing icon. |
| `scripts/build-openai-zip.sh` | Builds the ChatGPT/Codex upload ZIP from `openai/sketchy/` plus `plugins/sketchy/skills/`. |

Skills live only in `plugins/sketchy/skills/`; edit them there.

## Release

- **Claude:** bump `version` in `plugins/sketchy/.claude-plugin/plugin.json` and merge to `main`. The directory picks up new commits on the tracked branch.
- **ChatGPT:** bump `version` in `openai/sketchy/.codex-plugin/plugin.json`, run `scripts/build-openai-zip.sh`, and upload `dist/sketchy-openai-<version>.zip` as a new version of the existing plugin in the OpenAI Plugins dashboard.
