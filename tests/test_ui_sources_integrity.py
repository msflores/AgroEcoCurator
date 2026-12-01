"""Testes da fase 3B.2: catálogo de fontes e área de integridade."""

from __future__ import annotations

import http.client
import json
import re
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any, Callable

from curator.api import create_server
from curator.config import Config
from curator.loader import load_snapshot
from curator.provider import SnapshotProvider
from tests.helpers import (
    AUDIT_REL,
    CATALOG_REL,
    EXAMPLES_REL,
    MANIFEST_REL,
    PROJECT_ROOT,
    load_jsonl,
    make_fixture,
    write_jsonl,
)

UI_ROOT = PROJECT_ROOT / "ui"


def _extra_catalog(root: Path) -> None:
    rows = load_jsonl(root / CATALOG_REL)
    base = rows[0]
    new_rows = [
        dict(
            base,
            source_id="PDF-001",
            title="Fonte usada no piloto",
            authors="Teste",
            institution="Instituição A",
            year=2026,
            source_type="pdf",
            rights_status="cleared_with_attribution",
            license_declared="CC BY 4.0",
            eligible_for_1a=True,
            original_ref="data/private.pdf",
        ),
        dict(
            base,
            source_id="PDF-002",
            title="Fonte pendente",
            authors="Autoria B",
            institution=None,
            year=2024,
            source_type="pdf",
            rights_status="pending",
            license_declared="license_not_declared",
            eligible_for_1a=False,
        ),
        dict(
            base,
            source_id="WEB-001",
            title="Página web bloqueada",
            authors=None,
            institution="Instituição C",
            year=2023,
            source_type="web",
            rights_status="blocked",
            license_declared="license_not_declared",
            eligible_for_1a=False,
        ),
        dict(
            base,
            source_id="NORM-001",
            title="Norma oficial",
            authors=None,
            institution="Órgão Oficial",
            year=2022,
            source_type="norma_oficial",
            rights_status="official_text_no_copyright",
            license_declared="Texto oficial",
            eligible_for_1a=True,
        ),
    ]
    write_jsonl(root / CATALOG_REL, new_rows)


def _manifest_outside_coverage(root: Path) -> None:
    path = root / MANIFEST_REL
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["inputs"]["data/pilot_1c/audit_draft.jsonl"] = "0" * 64
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _degrade_snapshot(root: Path) -> None:
    _manifest_outside_coverage(root)
    examples = load_jsonl(root / EXAMPLES_REL)
    examples[0]["completion"][0]["content"] = "Resposta alterada após o hash."
    write_jsonl(root / EXAMPLES_REL, examples)
    audits = load_jsonl(root / AUDIT_REL)
    audits[0]["review"]["factual"]["content_sha256"] = "0" * 64
    write_jsonl(root / AUDIT_REL, audits)


class SourcesIntegrityServerMixin(unittest.TestCase):
    num_examples = 3
    mutate: Callable[[Path], None] | None = None

    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.fixture = make_fixture(self.root, num_examples=self.num_examples)
        if self.mutate is not None:
            self.mutate(self.root)
        self.config = Config(self.root)
        self.provider = SnapshotProvider(
            self.config,
            load_snapshot(self.config),
            cooldown_seconds=0.0,
        )
        self.server = create_server(
            self.config,
            self.provider,
            port=0,
            ui_root=UI_ROOT,
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = int(self.server.server_address[1])
        self.addCleanup(self._stop)

    def _stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def request(self, path: str) -> tuple[int, dict[str, str], str, Any]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        connection.request("GET", path)
        response = connection.getresponse()
        raw = response.read()
        headers = {key.lower(): value for key, value in response.getheaders()}
        text = raw.decode("utf-8", "replace")
        payload = None
        if "application/json" in headers.get("content-type", "") and text:
            payload = json.loads(text)
        connection.close()
        return response.status, headers, text, payload

    def api(self, path: str) -> dict[str, Any]:
        status, _, text, payload = self.request(path)
        self.assertEqual(status, 200, text)
        return payload

    def assert_no_absolute_path(self, payload: dict[str, Any]) -> None:
        text = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn(str(self.root), text)
        self.assertIsNone(re.search(r'"/(?:home|mnt|tmp|Users)/', text))


class SourcesRouteTest(SourcesIntegrityServerMixin):
    mutate = staticmethod(_extra_catalog)

    def test_serves_catalog_and_source_detail_as_the_same_shell(self) -> None:
        for path in ("/fontes", "/fontes/", "/fontes/PDF-001", "/integridade", "/integridade/"):
            status, headers, text, _ = self.request(path)
            self.assertEqual(status, 200, path)
            self.assertIn("text/html", headers["content-type"])
            self.assertIn("AgroEco Curator", text)
            self.assertIn('id="view-sources"', text)
            self.assertIn('id="view-source"', text)
            self.assertIn('id="view-integrity"', text)

    def test_rejects_unsafe_source_pages(self) -> None:
        for path in (
            "/fontes/../README.md",
            "/fontes/%2e%2e/README.md",
            "/fontes/%2e%2e%2fREADME.md",
            "/fontes/PDF-001/extra",
            "/fontes/%2fetc%2fpasswd",
        ):
            status, _, text, payload = self.request(path)
            self.assertEqual(status, 404, path)
            self.assertIsNotNone(payload, path)
            self.assertEqual(payload["error"]["code"], "not_found", path)
            self.assertNotIn("import hmac", text, path)


class SourcesApiTest(SourcesIntegrityServerMixin):
    mutate = staticmethod(_extra_catalog)

    def test_list_search_filters_sort_and_pagination(self) -> None:
        payload = self.api("/api/sources?limit=200&sort=source_id&order=asc")
        self.assertEqual(payload["data"]["total"], 4)
        self.assertEqual(
            [item["source_id"] for item in payload["data"]["items"]],
            ["NORM-001", "PDF-001", "PDF-002", "WEB-001"],
        )
        self.assertNotIn("original_ref", json.dumps(payload))
        self.assert_no_absolute_path(payload)

        used = {item["source_id"]: item["used_by_pilot"] for item in payload["data"]["items"]}
        self.assertTrue(used["PDF-001"])
        self.assertFalse(used["WEB-001"])

        payload = self.api("/api/sources?q=pendente")
        self.assertEqual([item["source_id"] for item in payload["data"]["items"]], ["PDF-002"])

        payload = self.api("/api/sources?source_type=web")
        self.assertEqual([item["source_id"] for item in payload["data"]["items"]], ["WEB-001"])

        payload = self.api("/api/sources?rights_status=blocked")
        self.assertEqual([item["source_id"] for item in payload["data"]["items"]], ["WEB-001"])

        payload = self.api("/api/sources?eligible_for_1a=true")
        self.assertEqual(
            {item["source_id"] for item in payload["data"]["items"]},
            {"NORM-001", "PDF-001"},
        )

        payload = self.api("/api/sources?eligible_for_1a=false")
        self.assertEqual(payload["data"]["total"], 2)

        payload = self.api("/api/sources?used_by_pilot=true")
        self.assertEqual([item["source_id"] for item in payload["data"]["items"]], ["PDF-001"])

        payload = self.api("/api/sources?used_by_pilot=false")
        self.assertEqual(payload["data"]["total"], 3)

        payload = self.api("/api/sources?sort=source_id&order=desc&limit=2&offset=1")
        self.assertEqual(payload["data"]["total"], 4)
        self.assertEqual(
            [item["source_id"] for item in payload["data"]["items"]],
            ["PDF-002", "PDF-001"],
        )
        self.assertEqual(payload["data"]["limit"], 2)
        self.assertEqual(payload["data"]["offset"], 1)
        self.assertEqual(payload["meta"]["pagination"]["returned"], 2)

        for path in (
            "/api/sources?eligible_for_1a=maybe",
            "/api/sources?used_by_pilot=maybe",
            "/api/sources?sort=nope",
            "/api/sources?unknown=1",
        ):
            status, _, _, error = self.request(path)
            self.assertEqual(status, 400, path)
            self.assertIn(
                error["error"]["code"],
                {"invalid_parameter", "unknown_parameter"},
                path,
            )

    def test_detail_exposes_metadata_related_examples_and_safe_urls(self) -> None:
        payload = self.api("/api/sources/PDF-001")
        detail = payload["data"]
        self.assertEqual(detail["source_id"], "PDF-001")
        self.assertEqual(detail["title"], "Fonte usada no piloto")
        self.assertEqual(detail["rights_status"], "cleared_with_attribution")
        self.assertTrue(detail["eligible_for_1a"])
        self.assertTrue(detail["used_by_pilot"])
        self.assertEqual(detail["related_examples_count"], 3)
        self.assertEqual(len(detail["related_examples"]), 3)
        self.assertEqual(detail["integrity"]["eligible_for_1a_recalculated"], "ok")
        self.assertNotIn("original_ref", json.dumps(detail))
        self.assert_no_absolute_path(payload)

        for example in detail["related_examples"]:
            self.assertIn(example["example_id"], {"EX001", "EX002", "EX003"})
            self.assertIn("reference", example)
            self.assertTrue(example["reference"]["url"].startswith("https://"))

        blocked = self.api("/api/sources/WEB-001")["data"]
        self.assertEqual(blocked["rights_status"], "blocked")
        self.assertFalse(blocked["eligible_for_1a"])
        self.assertFalse(blocked["used_by_pilot"])

        status, _, _, error = self.request("/api/sources/NOPE")
        self.assertEqual(status, 404)
        self.assertEqual(error["error"]["code"], "source_not_found")


class IntegrityApiTest(SourcesIntegrityServerMixin):
    mutate = staticmethod(_manifest_outside_coverage)

    def test_integrity_exposes_checks_prompts_and_manifest_coverage(self) -> None:
        payload = self.api("/api/integrity")
        data = payload["data"]
        self.assertEqual(
            set(data["checks"]),
            {"content", "blocks", "effective", "eligibility", "rights", "catalog", "manifest"},
        )
        self.assertEqual(data["checks"]["manifest"]["ok"], 4)
        self.assertEqual(data["checks"]["manifest"]["status"], "ok")
        self.assertEqual(
            data["manifest_unverified"], ["data/pilot_1c/audit_draft.jsonl"]
        )
        self.assertFalse(data["degraded"])
        self.assertEqual(len(data["prompts"]), 1)
        self.assertTrue(next(iter(data["prompts"].values()))["loaded"])
        self.assertEqual(data["quarantine"], [])
        self.assertEqual(data["divergent_dimensions"], [])
        self.assert_no_absolute_path(payload)


class DegradedIntegrityTest(SourcesIntegrityServerMixin):
    mutate = staticmethod(_degrade_snapshot)

    def test_degraded_snapshot_exposes_divergences_quarantine_and_coverage(self) -> None:
        payload = self.api("/api/integrity")
        data = payload["data"]
        self.assertTrue(data["degraded"])
        self.assertEqual(data["checks"]["content"]["divergent"], 1)
        self.assertEqual(data["checks"]["blocks"]["divergent"], 1)
        self.assertIn("EX001", [item["example_id"] for item in data["quarantine"]])
        self.assertIn(
            {"example_id": "EX001", "dimension": "factual"},
            data["divergent_dimensions"],
        )
        self.assertIn("data/pilot_1c/audit_draft.jsonl", data["manifest_unverified"])
        self.assertTrue(data["warnings"])
        self.assert_no_absolute_path(payload)


class SourcesIntegrityUiSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = (UI_ROOT / "index.html").read_text(encoding="utf-8")
        cls.css = (UI_ROOT / "styles.css").read_text(encoding="utf-8")
        cls.script = (UI_ROOT / "app.js").read_text(encoding="utf-8")

    def test_navigation_exposes_sources_and_integrity(self) -> None:
        for href, nav in (
            ("/fontes", "sources"),
            ("/integridade", "integrity"),
        ):
            self.assertIn('href="' + href + '"', self.html)
            self.assertIn('data-nav="' + nav + '"', self.html)
        self.assertIn('id="view-sources"', self.html)
        self.assertIn('id="view-source"', self.html)
        self.assertIn('id="view-integrity"', self.html)
        self.assertIn("sources-table", self.html)
        self.assertIn("sources-pagination", self.html)
        self.assertIn("integrity-content", self.html)

    def test_sources_use_server_side_parameters_and_preserve_context(self) -> None:
        for key in (
            "q",
            "source_type",
            "rights_status",
            "eligible_for_1a",
            "used_by_pilot",
            "institution",
            "language",
            "topic",
            "sort",
            "order",
            "limit",
            "offset",
        ):
            self.assertIn('"' + key + '"', self.script, key)
        for token in (
            "/api/sources?",
            "fetchSourceList",
            "ensureSourceReference",
            "buildSourceListUrl",
            "sourceDetailUrl",
            "SOURCE_CONTEXT_KEYS",
            "history.pushState",
            "popstate",
            "source-back",
            "#fonte-",
        ):
            self.assertIn(token, self.script, token)
        self.assertIn('role="search"', self.html)
        self.assertIn("sources-search", self.html)
        self.assertIn("sources-filter-form", self.html)
        self.assertIn("aria-sort", self.script)
        self.assertIn("Nenhuma fonte corresponde", self.script)
        self.assertIn("A API recusou a consulta", self.script)

    def test_source_detail_separates_rights_use_and_example_eligibility(self) -> None:
        for label in (
            "Metadados da fonte",
            "Direitos declarados",
            "Elegibilidade e uso",
            "Exemplos relacionados",
            "Situação de direitos",
            "Licença declarada",
            "Elegível para 1A",
            "Uso no piloto",
            "Presente no catálogo",
        ):
            self.assertIn(label, self.script, label)
        for note in (
            "não é parecer jurídico",
            "não autoriza automaticamente",
            "pode estar no catálogo sem ser usada",
            "pode ser usada sem ser elegível",
            "pode ser elegível sem que o exemplo",
            "não substitui a elegibilidade",
        ):
            self.assertIn(note, self.script, note)
        self.assertIn("/exemplos/", self.script)

    def test_public_urls_are_restricted_to_http_and_https(self) -> None:
        self.assertIn("function isPublicHttpUrl", self.script)
        self.assertIn("parsed.protocol === \"http:\"", self.script)
        self.assertIn("parsed.protocol === \"https:\"", self.script)
        self.assertIn('rel: "noopener noreferrer"', self.script)
        self.assertIn('target: "_blank"', self.script)
        self.assertIn("publicUrlLink", self.script)

    def test_integrity_presents_checks_manifest_and_states(self) -> None:
        for label in (
            "Identificação e estado",
            "Resumo da integridade",
            "Checks do snapshot",
            "Divergências por registro e dimensão",
            "Cobertura de arquivos",
            "Cobertos pelo manifesto",
            "Existem, mas estão fora do manifesto",
            "Ausentes ou divergentes",
            "Avisos e observações do backend",
            "Registros em quarentena",
            "Limites desta tela",
        ):
            self.assertIn(label, self.script, label)
        for label in ("Verificado", "Atenção", "Divergência", "Não verificado"):
            self.assertIn(label, self.script, label)
        for note in (
            "fora da cobertura",
            "não foram verificados",
            "não estão corrompidos",
            "não cobre necessariamente todos os arquivos",
            "A Base de Datasets permanece a fonte da verdade",
            "estritamente de leitura",
            "não implicam aprovação humana ou jurídica",
            "não significa correção agronômica",
        ):
            self.assertIn(note, self.script, note)
        self.assertIn("/api/integrity", self.script)
        self.assertIn("/api/meta", self.script)
        self.assertIn("/api/summary", self.script)
        self.assertIn("renderIntegrityView", self.script)

    def test_manifest_paths_are_sanitized_and_example_links_exist(self) -> None:
        self.assertIn("function safePathLabel", self.script)
        self.assertIn("safePathLabel(path)", self.script)
        self.assertIn("divergence-table", self.script)
        self.assertIn('"/exemplos/" + encodeURIComponent', self.script)
        self.assertIn('"/fontes/" + encodeURIComponent', self.script)

    def test_read_only_and_no_protected_document_access(self) -> None:
        combined = self.html + "\n" + self.script
        for forbidden in (
            "Aprovar fonte",
            "Rejeitar fonte",
            "Editar metadados",
            "Editar direitos",
            "Resolver divergência",
            "Corrigir divergência",
            "Alterar elegibilidade",
            "Salvar alteração",
        ):
            self.assertNotIn(forbidden, combined, forbidden)
        for forbidden in (
            "original_ref",
            "data/review",
            "excerpts",
            ".pdf",
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "document.write",
            "eval(",
            "new Function",
        ):
            self.assertNotIn(forbidden, self.script, forbidden)
        self.assertNotIn('method: "PUT"', self.script)
        self.assertNotIn('method: "PATCH"', self.script)
        self.assertNotIn('method: "DELETE"', self.script)
        self.assertIn("textContent", self.script)
        self.assertIn("createElement", self.script)

    def test_styles_cover_sources_and_integrity_areas(self) -> None:
        for selector in (
            ".sources-table",
            ".source-row",
            ".related-example",
            ".coverage-grid",
            ".coverage-card",
            ".integrity-checks-table",
            ".divergence-table",
            ".quarantine-list",
            ".issue-list",
            ".security-list",
            ".external-link",
        ):
            self.assertIn(selector, self.css, selector)


if __name__ == "__main__":
    unittest.main()
