#!/usr/bin/env python3
"""Check fgstack skills, the README table, scripts, and untracked local/."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

FOLD_MARKERS = {">", ">-", ">+", "|", "|-", "|+"}
OPENAI_FIELDS = ("display_name", "short_description", "default_prompt")
CHECKED_SCRIPTS = (
    ("scripts/install.sh", "bash"),
    ("scripts/validate_stack.py", "python"),
    ("skills/babysit-pr/scripts/pr-wait", "python"),
)
SKILL_ROW = re.compile(r"^\|\s*`([^`]+)`\s*\|")


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1].strip()
    return value.strip()


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Parse a leading YAML frontmatter block into scalar strings."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return None

    data: dict[str, str] = {}
    key: str | None = None
    parts: list[str] = []

    def flush() -> None:
        nonlocal key, parts
        if key is not None:
            data[key] = " ".join(part for part in parts if part).strip()
        key = None
        parts = []

    key_re = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")
    for line in lines[1:end]:
        if not line.strip():
            continue
        if line[0] in " \t":
            if key is not None:
                parts.append(line.strip())
            continue
        match = key_re.match(line)
        if not match:
            continue
        flush()
        key = match.group(1)
        raw = match.group(2).strip()
        parts = [] if raw in FOLD_MARKERS else [_unquote(raw)]
    flush()
    return data


def parse_yaml_scalars(text: str) -> dict[str, str]:
    """Collect one-line scalar keys from a small YAML document."""
    data: dict[str, str] = {}
    key_re = re.compile(r"^([A-Za-z0-9_]+):\s*(.*)$")
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = key_re.match(stripped)
        if not match:
            continue
        raw = match.group(2).strip()
        if not raw or raw in FOLD_MARKERS or raw[0] in "{[":
            continue
        data[match.group(1)] = _unquote(raw)
    return data


def parse_readme_skills(text: str) -> tuple[bool, set[str]]:
    """Return (section_found, skill names) from the README Skills table."""
    found = False
    in_section = False
    names: set[str] = set()
    for line in text.splitlines():
        if not in_section:
            if line.strip() == "## Skills":
                in_section = True
                found = True
            continue
        if line.startswith("#"):
            break
        match = SKILL_ROW.match(line)
        if match:
            names.add(match.group(1).strip())
    return found, names


def tracked_local_files(root: Path) -> list[str] | None:
    """Tracked paths under local/, or None when root is not its own git repo."""
    top = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
    )
    if top.returncode != 0:
        return None
    try:
        toplevel = Path(top.stdout.strip()).resolve()
    except OSError:
        return None
    if toplevel != root.resolve():
        return None
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--", "local"],
        capture_output=True,
        text=True,
    )
    if listed.returncode != 0:
        detail = listed.stderr.strip() or "git ls-files failed"
        return [detail]
    return [line.strip() for line in listed.stdout.splitlines() if line.strip()]


def _check_skill(skill_dir: Path, errors: list[str]) -> None:
    name = skill_dir.name
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"skills/{name}/SKILL.md: missing")
        front = None
    else:
        front = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        if front is None:
            errors.append(f"skills/{name}/SKILL.md: missing YAML frontmatter")
        else:
            skill_name = front.get("name", "")
            description = front.get("description", "")
            if not skill_name:
                errors.append(f"skills/{name}/SKILL.md: missing frontmatter field 'name'")
            elif skill_name != name:
                errors.append(
                    f"skills/{name}/SKILL.md: name {skill_name!r} does not match directory {name!r}"
                )
            if not description:
                errors.append(f"skills/{name}/SKILL.md: missing frontmatter field 'description'")

    openai = skill_dir / "agents" / "openai.yaml"
    if not openai.is_file():
        errors.append(f"skills/{name}/agents/openai.yaml: missing")
        return
    scalars = parse_yaml_scalars(openai.read_text(encoding="utf-8"))
    for field in OPENAI_FIELDS:
        if not scalars.get(field, "").strip():
            errors.append(f"skills/{name}/agents/openai.yaml: missing or empty {field!r}")


def _check_script(root: Path, relative: str, kind: str, errors: list[str]) -> None:
    path = root / relative
    if not path.is_file():
        errors.append(f"{relative}: missing")
        return
    if not os.access(path, os.X_OK):
        errors.append(f"{relative}: not executable")
    if kind == "bash":
        result = subprocess.run(
            ["bash", "-n", str(path)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip() or "bash -n failed"
            errors.append(f"{relative}: syntax error: {detail}")
        return
    try:
        ast.parse(path.read_text(encoding="utf-8"), filename=relative)
    except SyntaxError as exc:
        errors.append(f"{relative}: syntax error: {exc}")


def validate(root: Path) -> list[str]:
    """Return human-readable errors. An empty list means the stack is valid."""
    errors: list[str] = []
    root = root.resolve()
    skills_root = root / "skills"
    disk_skills: set[str] = set()
    if not skills_root.is_dir():
        errors.append("skills/: missing")
    else:
        for skill_dir in sorted(path for path in skills_root.iterdir() if path.is_dir()):
            disk_skills.add(skill_dir.name)
            _check_skill(skill_dir, errors)

    readme = root / "README.md"
    if not readme.is_file():
        errors.append("README.md: missing")
        listed: set[str] = set()
        section_found = False
    else:
        section_found, listed = parse_readme_skills(readme.read_text(encoding="utf-8"))
    if not section_found:
        errors.append("README.md: missing Skills section")
    for name in sorted(disk_skills - listed):
        errors.append(f"README.md: missing skill {name!r} from the Skills table")
    for name in sorted(listed - disk_skills):
        errors.append(f"README.md: unknown skill {name!r} in the Skills table")

    for relative, kind in CHECKED_SCRIPTS:
        _check_script(root, relative, kind, errors)

    tracked = tracked_local_files(root)
    if tracked:
        for path in tracked:
            errors.append(f"local/: tracked by git ({path})")
    return errors


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    errors = validate(root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1
    skills_root = root / "skills"
    skill_count = sum(1 for path in skills_root.iterdir() if path.is_dir()) if skills_root.is_dir() else 0
    print(f"OK: {skill_count} skills, README table, scripts, and local/ tracking.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
