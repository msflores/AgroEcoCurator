from __future__ import annotations

import unittest
from pathlib import Path

from curator.config import Config
from curator.integrity import sha256_file
from curator.loader import load_snapshot
from tests.helpers import BASE_ROOT


def tree_state(root: Path) -> dict[str, tuple[int, int, str]]:
    state: dict[str, tuple[int, int, str]] = {}
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts:
            continue
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        stat = path.stat()
        state[relative] = (stat.st_size, stat.st_mtime_ns, sha256_file(path))
    return state


class RealDatasetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not BASE_ROOT.is_dir():
            raise unittest.SkipTest(f"Base real não encontrada em {BASE_ROOT}")
        if not (BASE_ROOT / "scripts" / "schema_rules.py").is_file():
            raise unittest.SkipTest("schema_rules.py real não encontrado")

    def test_integracao_com_a_base_real_e_ausencia_de_escrita(self) -> None:
        before = tree_state(BASE_ROOT)
        snapshot = load_snapshot(Config(BASE_ROOT))
        after = tree_state(BASE_ROOT)

        self.assertEqual(before, after, "A Base de Datasets foi modificada durante a leitura.")

        self.assertEqual(len(snapshot.examples), 60)
        self.assertEqual(len(snapshot.audits), 60)
        self.assertEqual(len(snapshot.provenance), 60)
        self.assertEqual(len(snapshot.catalog), 136)

        self.assertEqual(snapshot.checks["content"].total, 60)
        self.assertEqual(snapshot.checks["content"].ok, 60)
        self.assertEqual(snapshot.checks["content"].divergent, 0)
        self.assertEqual(snapshot.checks["blocks"].total, 360)
        self.assertEqual(snapshot.checks["blocks"].ok, 360)
        self.assertEqual(snapshot.checks["blocks"].divergent, 0)
        self.assertEqual(snapshot.checks["effective"].total, 360)
        self.assertEqual(snapshot.checks["effective"].ok, 360)
        self.assertEqual(snapshot.checks["eligibility"].ok, 60)
        self.assertEqual(snapshot.checks["rights"].ok, 60)
        self.assertEqual(snapshot.checks["catalog"].ok, 136)
        self.assertEqual(snapshot.checks["manifest"].ok, 4)

        self.assertEqual(snapshot.quarantined, {})
        self.assertEqual(snapshot.divergent_dimensions, set())
        self.assertEqual(snapshot.warnings, [])
        self.assertFalse(snapshot.degraded)

        self.assertEqual(snapshot.summary.catalog_total, 136)
        self.assertEqual(snapshot.summary.catalog_eligible, 27)
        self.assertEqual(snapshot.summary.catalog_ineligible, 109)
        self.assertEqual(snapshot.summary.used_sources, 21)
        self.assertEqual(snapshot.summary.unused_sources, 115)

        for profile in ("experimental_1a", "validated", "publication"):
            self.assertEqual(snapshot.summary.eligibility[profile]["blocked"], 60)
            self.assertEqual(snapshot.summary.eligibility[profile].get("eligible", 0), 0)

        self.assertTrue(snapshot.git.available)
        self.assertFalse(snapshot.git.dirty)
        self.assertIsNotNone(snapshot.git.commit)
        self.assertEqual(snapshot.git.branch, "main")

    def test_base_permanece_sem_arquivos_novos(self) -> None:
        before = set(tree_state(BASE_ROOT))
        load_snapshot(Config(BASE_ROOT))
        after = set(tree_state(BASE_ROOT))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
