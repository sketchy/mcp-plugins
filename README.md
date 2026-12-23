# Sketchy MCP plugins

This repository packages the Sketchy MCP server (`https://cortex-api.sketchy.com/mcp`) together with
**skills**: written instructions that teach Claude and ChatGPT how to do a Sketchy task well, such as
turning a sketch's symbols into flashcards. One copy of each skill ships to both the Claude directory
and the ChatGPT plugin directory.

You don't need to be an engineer to change a skill. Open this repository in Claude Code or Cursor and
ask the agent in plain language; it follows the rules in `AGENTS.md` to check, package, and publish
your change.

## What's in here

| Path | What it is |
| --- | --- |
| `plugins/sketchy/skills/` | Every skill, one folder each. **This is the only place you edit skills.** |
| `plugins/sketchy/` | The Claude plugin: its manifest, connector link, README, license, and icon. |
| `openai/sketchy/` | ChatGPT-only files: its manifest, connector link, and icon. |
| `scripts/check.py` | Checks skills and manifests against the directories' rules. |
| `scripts/build-openai-zip.sh` | Builds the ZIP that gets uploaded to OpenAI. |
| `AGENTS.md` | Rules the AI agent follows in this repository. |

## What a skill looks like

A skill is a folder with a `SKILL.md` file and, optionally, supporting files:

```text
plugins/sketchy/skills/
  sketchy-flash-card-creator/
    SKILL.md              instructions (required)
    references/           extra Markdown the skill can point to
    assets/               templates and images
```

`SKILL.md` starts with a short header, then the instructions:

```markdown
---
name: sketchy-study-plan
description: Build a week-by-week Sketchy study plan from a syllabus or exam date. Use when a learner shares a syllabus, a course schedule, or asks what to watch before an exam.
---

# Sketchy study plan

1. Ask which program the learner is in (Medical, PA, NP, or MCAT) if they haven't said.
2. Call `list_catalog` once for that program...
```

- **`name`**: the folder's name, in lowercase with hyphens, 27 characters or fewer.
- **`description`**: one line. Claude and ChatGPT read only this line to decide whether to use the
  skill, so describe the situations and the words a learner would use, not a summary of the file.
- **Instructions**: numbered steps, the defaults to use, and what a good answer looks like. Skills
  can only use the Sketchy connector's two tools: `search` (symbols, scenes, keyword lookup) and
  `list_catalog` (all lesson titles, links, and cases for a program).

## Update an existing skill

Ask the agent, for example:

> In the flashcard skill, make it ask whether the learner wants images on the back of the card
> before building the deck.

The agent edits the skill, bumps the version numbers, runs the checks, and shows you a summary. Say
yes and it pushes. See **After you push** below.

## Create a new skill

Ask the agent, for example:

> Create a new skill called sketchy-study-plan that turns a syllabus into a weekly plan of Sketchy
> lessons. It should ask for the program first, then use list_catalog, and link every lesson.

Before you start, know:

- **When it should trigger.** The phrases learners use. This becomes the description.
- **The steps.** What to ask, which tool to call, and what the reply should contain.
- **What it must not do.** For example: don't invent lesson titles, don't link outside Sketchy.

Until Sketchy is a Verified organization on Claude, new skills can contain only Markdown, text,
JSON, YAML, and images. No scripts, HTML, CSS, or JavaScript. If a skill needs code, talk to
engineering first.

If a skill needs something the connector can't do yet (a new tool, more data in results), that's a
change to the MCP server in `cortex-backend`. Ask engineering.

## After you push

Pushing to `main` updates Claude by itself and ChatGPT by hand:

- **Claude:** Anthropic's directory picks up the new commit and checks it, typically within a few
  hours. Passing versions publish automatically. Check the result on the plugin's page at
  [claude.ai/directory/manage](https://claude.ai/directory/manage).
- **ChatGPT:** someone with access to the OpenAI Plugins dashboard uploads
  `dist/sketchy-openai-<version>.zip` (built by `scripts/build-openai-zip.sh`) to the existing
  Sketchy plugin with **Upload new version**, resolves any findings, and submits it for review.

## Writing tips

- Test the skill before publishing: in claude.ai, upload a ZIP of `plugins/sketchy` under
  **Plugins > Add > Upload plugin** and try real learner requests.
- Avoid promises the tools can't keep ("every lesson", "guaranteed", "exactly what you need").
  OpenAI's review flags them.
- Never put passwords, API keys, internal links, or learner data in a skill. This repository is
  public.
