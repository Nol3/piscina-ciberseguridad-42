"""Tests de scripts/sync_portal.py: espejo exacto, --check y reparación de drift en destino temporal."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = Path(__file__).resolve().parent / "sync_portal.py"
DOCS = ROOT / "docs"
MANAGED_DIRS = ("assets", "caso-estudio")


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )


def managed_source() -> dict[str, bytes]:
    files = {"index.html": (DOCS / "index.html").read_bytes()}
    for folder in MANAGED_DIRS:
        for path in sorted((DOCS / folder).rglob("*")):
            if path.is_file() and not any(part.startswith(".") for part in path.relative_to(DOCS).parts):
                files[path.relative_to(DOCS).as_posix()] = path.read_bytes()
    return files


def managed_target(target: Path) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    if (target / "index.html").is_file():
        files["index.html"] = (target / "index.html").read_bytes()
    for folder in MANAGED_DIRS:
        base = target / folder
        if base.is_dir():
            for path in sorted(base.rglob("*")):
                if path.is_file():
                    files[path.relative_to(target).as_posix()] = path.read_bytes()
    return files


class SyncPortalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="sync_portal_test_"))
        self.target = self.tmp / "subsite"
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_copies_exact_mirror_and_check_passes(self) -> None:
        result = run("--target", str(self.target))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Sincronizado", result.stdout)
        self.assertEqual(managed_target(self.target), managed_source())
        self.assertIn("projects.js sha256 = ", result.stdout)
        check = run("--check", "--target", str(self.target))
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertIn("OK:", check.stdout)

    def test_check_reports_drift_and_sync_repairs(self) -> None:
        self.assertEqual(run("--target", str(self.target)).returncode, 0)
        (self.target / "assets" / "styles.css").write_text("/* cambiado */\n", encoding="utf-8")
        extra = self.target / "assets" / "sobra.txt"
        extra.write_text("x", encoding="utf-8")
        (self.target / "caso-estudio" / "index.html").unlink()

        check = run("--check", "--target", str(self.target))
        self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
        self.assertIn("distinto:  assets/styles.css", check.stdout)
        self.assertIn("sobra:     assets/sobra.txt", check.stdout)
        self.assertIn("falta:     caso-estudio/index.html", check.stdout)

        fix = run("--target", str(self.target))
        self.assertEqual(fix.returncode, 0, fix.stdout + fix.stderr)
        self.assertFalse(extra.exists())
        self.assertEqual(managed_target(self.target), managed_source())
        self.assertEqual(run("--check", "--target", str(self.target)).returncode, 0)

    def test_check_on_missing_target_fails_and_does_not_create_it(self) -> None:
        missing = self.tmp / "no-existe"
        check = run("--check", "--target", str(missing))
        self.assertEqual(check.returncode, 1, check.stdout + check.stderr)
        self.assertIn("DIFIERE", check.stdout)
        self.assertFalse(missing.exists())
        self.assertEqual(managed_target(missing), {})

    def test_sync_is_idempotent_and_default_target_is_portfolio_subsite(self) -> None:
        self.assertEqual(run("--target", str(self.target)).returncode, 0)
        second = run("--target", str(self.target))
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertIn("0 copiados/actualizados", second.stdout)
        probe = subprocess.run(
            [sys.executable, "-c", "import sys; sys.path.insert(0, 'scripts'); import sync_portal as s; print(s.DEFAULT_TARGET.as_posix())"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(probe.returncode, 0, probe.stderr)
        self.assertTrue(
            probe.stdout.strip().endswith("Portfolio_Nol3/public/piscina-ciberseguridad-42"),
            probe.stdout,
        )


if __name__ == "__main__":
    unittest.main()
