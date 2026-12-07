"""Unit tests for scripts/validate_stack.py."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "validate_stack.py"


def load_validator():
    loader = importlib.machinery.SourceFileLoader("validate_stack_mod", str(SCRIPT_PATH))
    spec = importlib.util.spec_from_loader("validate_stack_mod", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


validator = load_validator()


def write_exec(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)


def build_fixture(root: Path) -> None:
    """Create a minimal valid stack with two skills and the required scripts."""
    skills = ("alpha", "babysit-pr")
    rows = "\n".join(f"| `{name}` | `\"{name}\"` | Does {name}. |" for name in skills)
    (root / "README.md").write_text(
        "# Demo\n\n## Skills\n\n"
        "| Skill | Trigger | What it does |\n"
        "|---|---|---|\n"
        f"{rows}\n\n"
        "### Skill dependencies\n\n- none\n",
        encoding="utf-8",
    )
    for name in skills:
        skill = root / "skills" / name
        (skill / "agents").mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\n"
            f"name: {name}\n"
            "description: >-\n"
            f"  Do the {name} task when asked.\n"
            "---\n\n"
            f"# {name}\n",
            encoding="utf-8",
        )
        (skill / "agents" / "openai.yaml").write_text(
            "interface:\n"
            f'  display_name: "{name}"\n'
            f'  short_description: "Short {name}"\n'
            f'  default_prompt: "Use ${name} now."\n',
            encoding="utf-8",
        )
    write_exec(root / "scripts" / "install.sh", "#!/usr/bin/env bash\nexit 0\n")
    write_exec(root / "scripts" / "validate_stack.py", "#!/usr/bin/env python3\nprint('ok')\n")
    write_exec(
        root / "skills" / "babysit-pr" / "scripts" / "pr-wait",
        "#!/usr/bin/env python3\nprint('ok')\n",
    )


class ValidateStackTests(unittest.TestCase):
    def test_live_repo(self) -> None:
        errors = validator.validate(REPO_ROOT)
        self.assertEqual(errors, [], "\n".join(errors))

    def test_valid_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_fixture(root)
            self.assertEqual(validator.validate(root), [])

    def test_missing_frontmatter_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_fixture(root)
            (root / "skills" / "alpha" / "SKILL.md").write_text(
                "---\nname: alpha\n---\n\n# alpha\n",
                encoding="utf-8",
            )
            errors = validator.validate(root)
            self.assertTrue(any("missing frontmatter field 'description'" in error for error in errors), errors)
            self.assertTrue(all("alpha" in error for error in errors), errors)

    def test_mismatched_skill_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_fixture(root)
            skill = root / "skills" / "alpha" / "SKILL.md"
            skill.write_text(skill.read_text(encoding="utf-8").replace("name: alpha", "name: beta"), encoding="utf-8")
            errors = validator.validate(root)
            self.assertTrue(any("does not match directory 'alpha'" in error for error in errors), errors)
            self.assertTrue(all("alpha" in error for error in errors), errors)

    def test_readme_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_fixture(root)
            readme = root / "README.md"
            readme.write_text(
                readme.read_text(encoding="utf-8").replace(
                    "| `alpha` |",
                    "| `alpha` |\n| `phantom` | `\"phantom\"` | Not a skill. |",
                ),
                encoding="utf-8",
            )
            errors = validator.validate(root)
            self.assertTrue(any("unknown skill 'phantom'" in error for error in errors), errors)
            self.assertTrue(all("phantom" in error for error in errors), errors)

    def test_missing_openai_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_fixture(root)
            (root / "skills" / "alpha" / "agents" / "openai.yaml").unlink()
            errors = validator.validate(root)
            self.assertTrue(any("skills/alpha/agents/openai.yaml: missing" in error for error in errors), errors)
            self.assertTrue(all("alpha" in error for error in errors), errors)

    def test_tracked_local_files_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_fixture(root)
            local = root / "local"
            local.mkdir()
            (local / "secret.md").write_text("private\n", encoding="utf-8")
            env = os.environ.copy()
            env.pop("GIT_DIR", None)
            env.pop("GIT_WORK_TREE", None)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True, env=env)
            subprocess.run(["git", "add", "-A"], cwd=root, check=True, env=env)
            errors = validator.validate(root)
            self.assertTrue(any(error.startswith("local/:") and "secret.md" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
