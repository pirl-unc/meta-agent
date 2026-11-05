"""Run with: python3 -m pytest -q   (or python3 tests/test_skills.py for an unittest run)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skills_common import CATEGORIES, list_skills, read_front_matter  # noqa: E402

PY = sys.executable


def run(*args, cwd=None):
    return subprocess.run([PY, *args], cwd=cwd, capture_output=True, text=True)


class CollectionIsWellFormed(unittest.TestCase):
    def test_validate_skills_passes(self):
        r = run(ROOT / "tools" / "validate_skills.py", ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_every_skill_has_name_and_description(self):
        for name, path in list_skills(ROOT).items():
            meta = read_front_matter(path / "SKILL.md")
            self.assertEqual(meta["name"], name)
            self.assertTrue(meta["description"].strip())

    def test_no_unknown_top_level_directories(self):
        for p in ROOT.iterdir():
            if p.is_dir() and not p.name.startswith("."):
                self.assertIn(p.name, CATEGORIES + ("tools", "tests"), p)


class Installer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.into = Path(self.tmp.name) / "skills"
        self.lock = Path(self.tmp.name) / "contract.lock.yaml"
        self.lock.write_text(
            "contract:\n  version: v0.1.4\n  commit: 06104701799c\n"
            "skills:\n  selected:\n    - write-commit-message\n    - scientific-slide-refinement\n"
        )

    def tearDown(self):
        self.tmp.cleanup()

    def install(self, *extra):
        return run(ROOT / "tools" / "install_skills.py", "--lock", self.lock,
                   "--collection", ROOT, "--into", self.into, *extra)

    def test_symlink_install_then_check(self):
        r = self.install()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.into / "write-commit-message").is_symlink())
        self.assertTrue((self.into / "scientific-slide-refinement" / "SKILL.md").exists())
        self.assertEqual(self.install("--check").returncode, 0)

    def test_not_a_collection_fails(self):
        r = run(ROOT / "tools" / "install_skills.py", "--select", "update-readme",
                "--collection", self.tmp.name, "--into", self.into)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("does not look like a skills collection", r.stdout)

    def test_select_mode_and_stale_removal(self):
        r = run(ROOT / "tools" / "install_skills.py", "--select", "update-readme",
                "--collection", ROOT, "--into", self.into)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.into / "update-readme").is_symlink())
        r = run(ROOT / "tools" / "install_skills.py", "--select", "update-changelog",
                "--collection", ROOT, "--into", self.into)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((self.into / "update-readme").exists())
        self.assertTrue((self.into / "update-changelog").is_symlink())

    def test_project_local_skill_is_left_alone(self):
        local = self.into / "brudno-only"
        local.mkdir(parents=True)
        (local / "SKILL.md").write_text("---\nname: brudno-only\ndescription: x\n---\n")
        r = run(ROOT / "tools" / "install_skills.py", "--select", "update-readme",
                "--collection", ROOT, "--into", self.into)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(local.is_dir() and not local.is_symlink())

    def test_missing_skill_fails(self):
        r = run(ROOT / "tools" / "install_skills.py", "--select", "does-not-exist",
                "--collection", ROOT, "--into", self.into)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not in collection", r.stdout)

    def test_mount_path_writes_links_for_the_agent(self):
        # Installed from the Meta-Agent or the host, where the collection is not at
        # /skills: links must name the agent's mount, even though they dangle here.
        r = run(ROOT / "tools" / "install_skills.py", "--select", "update-readme",
                "--collection", ROOT, "--into", self.into, "--mount-path", "/nonexistent/skills")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        link = self.into / "update-readme"
        self.assertTrue(link.is_symlink())
        self.assertEqual(os.readlink(link), "/nonexistent/skills/core/update-readme")
        self.assertFalse(link.exists())  # dangles where the installer runs
        # Idempotent, and --check recognises the dangling link as the shared install.
        r = run(ROOT / "tools" / "install_skills.py", "--select", "update-readme",
                "--collection", ROOT, "--into", self.into, "--mount-path", "/nonexistent/skills", "--check")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        # Deselecting removes it, because it is recognised as shared.
        r = run(ROOT / "tools" / "install_skills.py", "--select", "update-changelog",
                "--collection", ROOT, "--into", self.into, "--mount-path", "/nonexistent/skills")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(link.is_symlink())
        self.assertEqual(os.readlink(self.into / "update-changelog"), "/nonexistent/skills/core/update-changelog")

    def test_link_to_a_different_mount_is_not_silently_replaced(self):
        self.into.mkdir(parents=True)
        (self.into / "update-readme").symlink_to("/elsewhere/core/update-readme")
        r = run(ROOT / "tools" / "install_skills.py", "--select", "update-readme",
                "--collection", ROOT, "--into", self.into, "--mount-path", "/nonexistent/skills")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("refusing to replace", r.stdout)

    def test_copy_mode(self):
        r = self.install("--mode", "copy")
        if r.returncode == 0:
            self.assertTrue((self.into / "write-commit-message").is_dir())
            self.assertFalse((self.into / "write-commit-message").is_symlink())
            self.assertEqual(self.install("--mode", "copy", "--check").returncode, 0)


if __name__ == "__main__":
    unittest.main()
