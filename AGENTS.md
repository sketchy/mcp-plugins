# mcp-plugins

Plugin packages that pair the Sketchy MCP server with skills, published to the Claude directory and
the ChatGPT (OpenAI) plugin directory. Most people working here are not engineers: content, product,
and learning-design teammates who edit skills through an AI agent. Read `README.md` for the layout
and the human-facing guide.

## Working with non-engineers

- Do the git and packaging work for the user. Don't ask them to run commands or edit JSON.
- Explain what you changed and what happens next in plain language. Name files by what they are
  ("the flashcard skill's instructions"), not only by path.
- Before you edit, restate the change you understood in one or two sentences. When the request is
  ambiguous, ask one question rather than guessing.
- Never invent Sketchy facts, lesson titles, URLs, or medical content. Skills must get content from
  the Sketchy MCP tools or the learner.

## Layout and source of truth

- `plugins/sketchy/skills/<skill-name>/` is the only copy of every skill. Both Claude and ChatGPT
  ship from it. Never create skills anywhere else.
- `plugins/sketchy/` is the Claude plugin. `openai/sketchy/` holds only ChatGPT's manifest,
  `.mcp.json`, and icon; the ChatGPT ZIP is assembled by `scripts/build-openai-zip.sh`.
- The Sketchy MCP server lives in the private `cortex-backend` repository. Its tools are `search`
  and `list_catalog`. A skill can only use these tools; anything needing a new or changed tool is an
  engineering request, not a change in this repository.

## Skill rules

- Folder name and the `name` in `SKILL.md` frontmatter must match, using lowercase letters,
  numbers, and single hyphens. Keep it at 27 characters or fewer (ChatGPT limits the combined
  plugin and skill name to 64).
- `description` is one line, at most 1,024 characters, and says when the skill should be used, in
  the words a learner would use.
- Name other files in the skill with plain relative paths (`references/card-design.md`).
- Until Sketchy is a Verified organization on Claude, new skills MUST contain only Markdown, text,
  JSON, YAML, and PNG/JPEG/GIF/WebP images. No scripts, HTML, CSS, or JavaScript. The existing
  `sketchy-flash-card-creator` scripts are waiting on verification; don't add more.
- No secrets, API keys, internal URLs, or personal data in any file. Everything here is public.
- No promises the tools can't keep ("every", "guaranteed", "exactly", "trusted by"). OpenAI's review
  flags them.

## Things that need an engineer or explicit approval

Stop and ask the user to confirm with an engineer before you:

- Change either `.mcp.json`, a plugin `name`, the `LICENSE`, or the icons
- Delete or rename an existing skill (people may already rely on its name)
- Add a top-level folder inside `plugins/sketchy/` (for example `bin/`, `hooks/`, `agents/`)
- Force-push, rewrite history, or change branches other than `main`

## Release workflow

Every change goes through these steps, in order:

1. `git pull --rebase origin main` before editing.
2. Make the change.
3. Bump `version` in BOTH `plugins/sketchy/.claude-plugin/plugin.json` and
   `openai/sketchy/.codex-plugin/plugin.json`: patch (`1.0.0` → `1.0.1`) for wording fixes, minor
   (`1.0.0` → `1.1.0`) for a new skill or a new capability. The two files keep separate version
   numbers; bump each from its own current value.
4. Run `python3 scripts/check.py`. Fix every ERROR. Report WARNINGs to the user.
5. Run `scripts/build-openai-zip.sh` and confirm it prints the ZIP path.
6. Show the user a short summary of the change and the new versions, and get a yes before pushing.
   Pushing to `main` publishes to the Claude directory automatically once Anthropic's checks pass.
7. Commit with `chore: <what changed>` (or `feat: add <skill> skill` for a new skill) and
   `git push origin main`.
8. Tell the user the two follow-ups that the push doesn't do:
   - ChatGPT: someone with OpenAI Plugins dashboard access uploads
     `dist/sketchy-openai-<version>.zip` as a new version of the Sketchy plugin and submits it.
   - Claude: check the plugin's page at claude.ai/directory/manage for the scan result.
