from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from curator.config import Config
from curator.issues import SnapshotBuildError
from curator.loader import load_snapshot
from curator.rules_bridge import RulesError, load_rules
from tests.helpers import (
    AUDIT_REL,
    EXAMPLES_REL,
    make_fixture,
    load_jsonl,
    write_jsonl,
)


class LoaderTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.fixture = make_fixture(self.root)

    def load(self):
        return load_snapshot(Config(self.root))

    def test_carregamento_correto(self) -> None:
        snapshot = self.load()
        self.assertEqual(len(snapshot.examples), 2)
        self.assertEqual(len(snapshot.audits), 2)
        self.assertEqual(len(snapshot.provenance), 2)
        self.assertEqual(len(snapshot.catalog), 1)
        self.assertEqual(snapshot.rules_version, "0.9")

        self.assertEqual(snapshot.checks["content"].ok, 2)
        self.assertEqual(snapshot.checks["content"].divergent, 0)
        self.assertEqual(snapshot.checks["blocks"].total, 12)
        self.assertEqual(snapshot.checks["blocks"].ok, 12)
        self.assertEqual(snapshot.checks["effective"].ok, 12)
        self.assertEqual(snapshot.checks["eligibility"].ok, 2)
        self.assertEqual(snapshot.checks["rights"].ok, 2)
        self.assertEqual(snapshot.checks["catalog"].ok, 1)
        self.assertEqual(snapshot.checks["manifest"].ok, 4)

        self.assertEqual(snapshot.quarantined, {})
        self.assertEqual(snapshot.warnings, [])
        self.assertFalse(snapshot.degraded)

        self.assertEqual(snapshot.summary.catalog_total, 1)
        self.assertEqual(snapshot.summary.catalog_eligible, 1)
        self.assertEqual(snapshot.summary.used_sources, 1)
        self.assertEqual(snapshot.summary.unused_sources, 0)
        self.assertEqual(snapshot.summary.eligibility["experimental_1a"]["blocked"], 2)
        self.assertEqual(snapshot.summary.eligibility["validated"]["blocked"], 2)
        self.assertEqual(snapshot.summary.eligibility["publication"]["blocked"], 2)

    def test_juncao_um_para_um_por_id(self) -> None:
        examples = load_jsonl(self.root / EXAMPLES_REL)
        write_jsonl(self.root / EXAMPLES_REL, examples[:-1])
        with self.assertRaises(SnapshotBuildError) as context:
            self.load()
        codes = {issue.code for issue in context.exception.errors}
        self.assertIn("ids_missing_in_examples", codes)

    def test_id_presente_no_exemplo_e_ausente_na_auditoria(self) -> None:
        audits = load_jsonl(self.root / AUDIT_REL)
        write_jsonl(self.root / AUDIT_REL, audits[:-1])
        with self.assertRaises(SnapshotBuildError) as context:
            self.load()
        codes = {issue.code for issue in context.exception.errors}
        self.assertIn("ids_missing_in_audits", codes)

    def test_id_duplicado(self) -> None:
        examples = load_jsonl(self.root / EXAMPLES_REL)
        examples.append(dict(examples[0]))
        write_jsonl(self.root / EXAMPLES_REL, examples)
        with self.assertRaises(SnapshotBuildError) as context:
            self.load()
        codes = {issue.code for issue in context.exception.errors}
        self.assertIn("duplicate_example_id", codes)

    def test_jsonl_invalido(self) -> None:
        path = self.root / EXAMPLES_REL
        with path.open("a", encoding="utf-8") as handle:
            handle.write("{linha inválida\n")
        with self.assertRaises(SnapshotBuildError) as context:
            self.load()
        codes = {issue.code for issue in context.exception.errors}
        self.assertIn("jsonl_invalid", codes)

    def test_hash_correto(self) -> None:
        snapshot = self.load()
        self.assertEqual(snapshot.checks["content"].ok, 2)
        self.assertEqual(snapshot.checks["content"].divergent, 0)
        self.assertEqual(snapshot.quarantined, {})

    def test_hash_divergente_e_quarentena(self) -> None:
        examples = load_jsonl(self.root / EXAMPLES_REL)
        examples[0]["completion"][0]["content"] = "Resposta alterada depois da auditoria."
        write_jsonl(self.root / EXAMPLES_REL, examples)

        snapshot = self.load()
        self.assertIn("EX001", snapshot.quarantined)
        self.assertIn("hash de conteúdo divergente", snapshot.quarantined["EX001"])
        self.assertEqual(snapshot.checks["content"].divergent, 1)
        self.assertTrue(any(i.code == "content_hash_mismatch" for i in snapshot.warnings))
        self.assertTrue(snapshot.degraded)

    def test_hash_de_bloco_divergente(self) -> None:
        audits = load_jsonl(self.root / AUDIT_REL)
        audits[0]["review"]["factual"]["content_sha256"] = "0" * 64
        write_jsonl(self.root / AUDIT_REL, audits)

        snapshot = self.load()
        self.assertIn(("EX001", "factual"), snapshot.divergent_dimensions)
        self.assertEqual(snapshot.checks["blocks"].divergent, 1)
        self.assertTrue(any(i.code == "block_hash_mismatch" for i in snapshot.warnings))
        self.assertNotIn("EX001", snapshot.quarantined)

    def test_campo_obrigatorio_ausente(self) -> None:
        audits = load_jsonl(self.root / AUDIT_REL)
        del audits[0]["review"]
        write_jsonl(self.root / AUDIT_REL, audits)
        with self.assertRaises(SnapshotBuildError) as context:
            self.load()
        codes = {issue.code for issue in context.exception.errors}
        self.assertIn("required_fields_missing", codes)

    def test_campo_obrigatorio_do_exemplo_ausente(self) -> None:
        examples = load_jsonl(self.root / EXAMPLES_REL)
        del examples[0]["chat_template_kwargs"]
        write_jsonl(self.root / EXAMPLES_REL, examples)
        with self.assertRaises(SnapshotBuildError) as context:
            self.load()
        codes = {issue.code for issue in context.exception.errors}
        self.assertIn("required_fields_missing", codes)

    def test_texto_vazio_quarentena(self) -> None:
        examples = load_jsonl(self.root / EXAMPLES_REL)
        examples[0]["completion"][0]["content"] = "   "
        write_jsonl(self.root / EXAMPLES_REL, examples)

        snapshot = self.load()
        self.assertIn("EX001", snapshot.quarantined)
        self.assertEqual(snapshot.checks["content"].skipped, 1)

    def test_catalogo_ausente(self) -> None:
        self.tempdir.cleanup()
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, ignore_errors=True))
        self.fixture = make_fixture(self.root, include_catalog=False)

        snapshot = self.load()
        self.assertEqual(snapshot.catalog, {})
        self.assertEqual(snapshot.checks["rights"].skipped, 2)
        self.assertTrue(any(i.code == "file_missing_optional" for i in snapshot.warnings))

    def test_proveniencia_ausente(self) -> None:
        self.tempdir.cleanup()
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, ignore_errors=True))
        self.fixture = make_fixture(
            self.root, include_provenance=False, include_manifest=False
        )

        snapshot = self.load()
        self.assertEqual(snapshot.provenance, {})
        self.assertTrue(any(i.code == "file_missing_optional" for i in snapshot.warnings))
        self.assertTrue(any(i.code == "provenance_incomplete" for i in snapshot.warnings))

    def test_prompt_ausente(self) -> None:
        self.tempdir.cleanup()
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, ignore_errors=True))
        self.fixture = make_fixture(
            self.root, include_prompt=False, include_manifest=False
        )

        snapshot = self.load()
        self.assertEqual(snapshot.checks["eligibility"].skipped, 2)
        self.assertTrue(any(i.code == "prompt_missing" for i in snapshot.warnings))

    def test_regras_incompativeis(self) -> None:
        rules_path = self.root / "scripts" / "schema_rules.py"
        content = rules_path.read_text(encoding="utf-8")
        content = content.replace('RULES_VERSION = "0.9"', 'RULES_VERSION = "9.9"')
        rules_path.write_text(content, encoding="utf-8")

        with self.assertRaises(RulesError):
            load_rules(self.root)


class ImportacaoRegrasTest(unittest.TestCase):
    def test_importacao_nao_cria_pycache(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            make_fixture(root)
            self.assertFalse((root / "scripts" / "__pycache__").exists())

    def test_carregamento_do_modulo_real(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            root = Path(tempdir)
            fixture = make_fixture(root)
            self.assertEqual(fixture.rules.version, "0.9")
            self.assertEqual(len(fixture.rules.dimensions), 6)
            self.assertTrue(callable(fixture.rules.module.content_sha256))


if __name__ == "__main__":
    unittest.main()
