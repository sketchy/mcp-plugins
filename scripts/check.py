#!/usr/bin/env python3
"""Checks the plugin packages against the Claude and OpenAI directory rules we know about.

Run before every push: python3 scripts/check.py
Exits non-zero when a blocking problem is found. Uses only the standard library.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = "sketchy"
CLAUDE_DIR = ROOT / "plugins" / PLUGIN
OPENAI_DIR = ROOT / "openai" / PLUGIN
SKILLS_DIR = CLAUDE_DIR / "skills"

NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
MAX_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
MAX_OPENAI_SKILL_IDENTITY_LENGTH = 64
# Anthropic accepts other file types only from Verified organizations.
CLAUDE_UNVERIFIED_ALLOWED_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico"}
SECRET_PATTERN = re.compile(r"(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}", re.IGNORECASE)

errors: list[str] = []
warnings: list[str] = []


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        errors.append(f"{path.relative_to(ROOT)}: can't read JSON ({err})")
        return {}


def read_frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        errors.append(f"{skill_md.relative_to(ROOT)}: must start with --- frontmatter --- lines")
        return {}
    if not text[match.end():].strip():
        errors.append(f"{skill_md.relative_to(ROOT)}: instructions after the frontmatter are empty")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            fields[key.strip()] = value.strip().strip("'\"")
    return fields


def check_skill(skill_dir: Path, openai_plugin_name: str) -> None:
    rel = skill_dir.relative_to(ROOT)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"{rel}: missing SKILL.md")
        return
    fields = read_frontmatter(skill_md)
    name = fields.get("name", "")
    description = fields.get("description", "")
    if not name:
        errors.append(f"{rel}/SKILL.md: frontmatter needs a name")
    elif name != skill_dir.name:
        errors.append(f"{rel}/SKILL.md: name '{name}' must match the folder name '{skill_dir.name}'")
    elif not NAME_PATTERN.match(name) or len(name) > MAX_NAME_LENGTH:
        errors.append(f"{rel}/SKILL.md: name must be lowercase letters, numbers, and single hyphens")
    if not description or description in {">", "|", ">-", "|-"}:
        errors.append(f"{rel}/SKILL.md: frontmatter needs a one-line description")
    elif len(description) > MAX_DESCRIPTION_LENGTH:
        errors.append(f"{rel}/SKILL.md: description is {len(description)} characters; the limit is {MAX_DESCRIPTION_LENGTH}")
    identity = f"{openai_plugin_name}:{skill_dir.name}"
    if len(identity) > MAX_OPENAI_SKILL_IDENTITY_LENGTH:
        limit = MAX_OPENAI_SKILL_IDENTITY_LENGTH - len(openai_plugin_name) - 1
        errors.append(f"{rel}: folder name is too long for ChatGPT; keep skill names to {limit} characters or fewer")

    for path in skill_dir.rglob("*"):
        if not path.is_file():
            continue
        file_rel = path.relative_to(ROOT)
        if path.name == ".DS_Store":
            errors.append(f"{file_rel}: delete this macOS file")
            continue
        if path.suffix.lower() not in CLAUDE_UNVERIFIED_ALLOWED_SUFFIXES:
            warnings.append(f"{file_rel}: Claude accepts this file type only once Sketchy is a Verified organization")
        if path.suffix.lower() in {".md", ".txt", ".json", ".yaml", ".yml", ".py", ".js", ".html", ".css"}:
            if SECRET_PATTERN.search(path.read_text(encoding="utf-8", errors="ignore")):
                errors.append(f"{file_rel}: looks like it contains a secret; remove it")


def check_manifest_version(manifest: dict, label: str) -> None:
    version = str(manifest.get("version", ""))
    if not SEMVER_PATTERN.match(version):
        errors.append(f"{label}: version '{version}' must look like 1.2.3")


def main() -> int:
    claude_manifest = read_json(CLAUDE_DIR / ".claude-plugin" / "plugin.json")
    openai_manifest = read_json(OPENAI_DIR / ".codex-plugin" / "plugin.json")
    check_manifest_version(claude_manifest, "Claude plugin.json")
    check_manifest_version(openai_manifest, "OpenAI plugin.json")
    read_json(CLAUDE_DIR / ".mcp.json")
    read_json(OPENAI_DIR / ".mcp.json")

    if (CLAUDE_DIR / "bin").exists():
        errors.append("plugins/sketchy/bin: a top-level bin/ folder stops claude.ai from installing the plugin")

    skill_dirs = sorted(path for path in SKILLS_DIR.iterdir() if path.is_dir())
    for stray in (path for path in SKILLS_DIR.iterdir() if path.is_file()):
        errors.append(f"{stray.relative_to(ROOT)}: files directly under skills/ are ignored; put each skill in its own folder")
    for skill_dir in skill_dirs:
        check_skill(skill_dir, str(openai_manifest.get("name", "")))

    print(f"Checked {len(skill_dirs)} skill(s): {', '.join(path.name for path in skill_dirs)}")
    print(f"Claude version {claude_manifest.get('version')}, ChatGPT version {openai_manifest.get('version')}")
    for warning in warnings:
        print(f"WARNING  {warning}")
    for error in errors:
        print(f"ERROR    {error}")
    print("FAILED" if errors else "PASSED")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
