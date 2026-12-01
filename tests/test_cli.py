from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import EXAMPLES_REL, PROJECT_ROOT, load_jsonl, make_fixture, write_jsonl


class CliTest(unittest.TestCase):
    def run_cli(self, root: Path) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run(
            [
                sys.executable,
                str(PROJECT_ROOT / "run.py"),
                "--dataset-root",
                str(root),
            ],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def test_diagnostico_sucesso(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            make_fixture(root)
            result = self.run_cli(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("AgroEco Curator — diagnóstico de leitura", result.stdout)
            self.assertIn("Exemplos: 2", result.stdout)
            self.assertIn("Fontes elegíveis para 1A: 1", result.stdout)
            self.assertIn("Status: OK", result.stdout)

    def test_diagnostico_falha_global(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            make_fixture(root)
            examples = load_jsonl(root / EXAMPLES_REL)
            write_jsonl(root / EXAMPLES_REL, examples[:-1])
            result = self.run_cli(root)
            self.assertEqual(result.returncode, 2)
            self.assertIn("FALHA GLOBAL", result.stdout)
            self.assertIn("Nenhum snapshot foi publicado", result.stdout)


if __name__ == "__main__":
    unittest.main()
