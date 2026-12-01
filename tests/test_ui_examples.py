"""Testes da fase 3B.1: lista pesquisável e ficha completa de exemplo."""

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
    EXAMPLES_REL,
    PROJECT_ROOT,
    load_jsonl,
    make_fixture,
    write_jsonl,
)

UI_ROOT = PROJECT_ROOT / "ui"


class ExamplesServerMixin(unittest.TestCase):
    """Sobe um servidor com fixture sintética e permite mutações controladas."""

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


class ExamplesRouteTest(ExamplesServerMixin):
    def test_serves_examples_and_detail_as_the_same_shell(self) -> None:
        status, headers, index, _ = self.request("/exemplos")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["content-type"])
        self.assertIn("AgroEco Curator", index)
        self.assertIn('id="view-examples"', index)

        status, headers, detail, _ = self.request("/exemplos/EX001")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["content-type"])
        self.assertEqual(detail, index)
        self.assertIn('id="view-example"', detail)

        status, _, _, _ = self.request("/exemplos/?category=A_conhecimento_conceitual")
        self.assertEqual(status, 200)

        status, _, _, _ = self.request("/api/examples?limit=1")
        self.assertEqual(status, 200)

    def test_rejects_unsafe_example_paths(self) -> None:
        paths = (
            "/exemplos/../README.md",
            "/exemplos/%2e%2e/README.md",
            "/exemplos/%2e%2e%2fREADME.md",
            "/exemplos/%252e%252e/README.md",
            "/exemplos/%2fetc%2fpasswd",
            "/exemplos/EX001/extra",
        )
        for path in paths:
            status, _, text, payload = self.request(path)
            self.assertEqual(status, 404, path)
            self.assertIsNotNone(payload, path)
            self.assertEqual(payload["error"]["code"], "not_found", path)
            self.assertNotIn("import hmac", text, path)

        status, _, text, payload = self.request("/exemplos/%00")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid_identifier")
        self.assertNotIn("import hmac", text)

    def test_unknown_example_page_is_served_but_api_reports_not_found(self) -> None:
        status, _, _, _ = self.request("/exemplos/EX999")
        self.assertEqual(status, 200)
        status, _, _, payload = self.request("/api/examples/EX999")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["code"], "example_not_found")


class ExamplesApiContractTest(ExamplesServerMixin):
    def test_list_search_filter_sort_and_pagination(self) -> None:
        payload = self.api("/api/examples?limit=200&sort=example_id&order=asc")
        self.assertEqual(payload["data"]["total"], 3)
        self.assertEqual(
            [item["example_id"] for item in payload["data"]["items"]],
            ["EX001", "EX002", "EX003"],
        )
        self.assertIn("snapshot_id", payload["meta"])

        payload = self.api("/api/examples?q=Pergunta+sint%C3%A9tica")
        self.assertEqual(payload["data"]["total"], 3)

        payload = self.api("/api/examples?q=Resposta+sint%C3%A9tica")
        self.assertEqual(payload["data"]["total"], 3)

        payload = self.api("/api/examples?q=EX002")
        self.assertEqual(payload["data"]["total"], 1)
        self.assertEqual(payload["data"]["items"][0]["example_id"], "EX002")

        payload = self.api("/api/examples?q=inexistente-xyz")
        self.assertEqual(payload["data"]["total"], 0)
        self.assertEqual(payload["data"]["items"], [])

        payload = self.api(
            "/api/examples?category=A_conhecimento_conceitual&competency_area=Solo+e+%C3%A1gua"
        )
        self.assertEqual(payload["data"]["total"], 3)

        payload = self.api("/api/examples?sort=example_id&order=desc&limit=200")
        self.assertEqual(payload["data"]["items"][0]["example_id"], "EX003")

        payload = self.api("/api/examples?sort=example_id&order=asc&limit=1&offset=1")
        self.assertEqual(payload["data"]["total"], 3)
        self.assertEqual(len(payload["data"]["items"]), 1)
        self.assertEqual(payload["data"]["items"][0]["example_id"], "EX002")
        self.assertEqual(payload["data"]["limit"], 1)
        self.assertEqual(payload["data"]["offset"], 1)

        for path in (
            "/api/examples?sort=senha",
            "/api/examples?limit=abc",
            "/api/examples?limit=0",
            "/api/examples?limit=201",
            "/api/examples?order=sideways",
        ):
            status, _, _, error = self.request(path)
            self.assertEqual(status, 400, path)
            self.assertIn("invalid_parameter", error["error"]["code"], path)

    def test_list_items_are_previews_with_review_and_eligibility(self) -> None:
        payload = self.api("/api/examples?limit=200")
        for item in payload["data"]["items"]:
            self.assertIn("question_preview", item)
            self.assertNotIn("prompt", item)
            self.assertNotIn("completion", item)
            self.assertLessEqual(len(item["question_preview"]), 160)
            self.assertEqual(len(item["dimensions"]), 6)
            for block in item["dimensions"].values():
                self.assertEqual(block["automated"], "pass")
                self.assertEqual(block["human"], "pending")
                self.assertEqual(block["effective"], "automated_pass")
            self.assertEqual(item["editorial_review"]["human_review"], "approved")
            self.assertEqual(item["rights"]["status"], "cleared_with_attribution")
            self.assertIn("license_status", item["rights"])
            self.assertEqual(item["classification"]["split"], "pilot_review")
            self.assertEqual(item["classification"]["example_status"], "in_review")
            self.assertEqual(
                item["classification"]["publication_decision"], "not_evaluated"
            )
            training = item["eligibility"]["training"]
            self.assertIn("experimental_1a", training)
            self.assertIn("validated", training)
            self.assertIn("publication", item["eligibility"])
            self.assertIn("integrity", item)
            self.assertIn("content", item)

    def test_detail_exposes_all_six_areas_without_recomputing(self) -> None:
        detail = self.api("/api/examples/EX001")["data"]
        self.assertEqual(detail["prompt"][0]["role"], "user")
        self.assertIn("Pergunta sintética 1", detail["prompt"][0]["content"])
        self.assertEqual(detail["completion"][0]["role"], "assistant")
        self.assertIn("Resposta sintética 1", detail["completion"][0]["content"])

        metadata = detail["metadata"]
        self.assertEqual(metadata["category"], "A_conhecimento_conceitual")
        self.assertEqual(metadata["competency_area"], "Solo e água")
        self.assertEqual(metadata["source_ids"], ["PDF-001"])
        self.assertEqual(metadata["creation_date"], "2026-01-01")

        dimensions = detail["review"]["dimensions"]
        self.assertEqual(len(dimensions), 6)
        for block in dimensions.values():
            self.assertIn("automated", block)
            self.assertIn("human", block)
            self.assertIn("effective", block)
            self.assertEqual(block["human"]["status"], "pending")
        self.assertEqual(detail["editorial_review"]["human_review"], "approved")
        self.assertIn("quality_notes", detail["editorial_review"])

        training = detail["eligibility"]["training"]
        self.assertEqual(
            set(training),
            {"experimental_1a", "validated"},
        )
        self.assertIn("publication", detail["eligibility"])
        for block in (
            training["experimental_1a"],
            training["validated"],
            detail["eligibility"]["publication"],
        ):
            self.assertIn("status", block)
            self.assertIsInstance(block.get("reasons"), list)

        self.assertEqual(detail["rights"]["status"], "cleared_with_attribution")
        self.assertIn("risk_tags", detail["rights"])
        self.assertNotIn("suggested_risk_tags", detail["rights"])

        self.assertEqual(len(detail["sources"]), 1)
        source = detail["sources"][0]
        self.assertEqual(source["source_id"], "PDF-001")
        self.assertEqual(source["rights_status"], "cleared_with_attribution")
        self.assertTrue(source["used_by_pilot"])

        provenance = detail["provenance"]
        self.assertFalse(provenance["pass2_applied"])
        self.assertEqual(len(provenance["dimensions"]), 6)

        content = detail["integrity"]["content"]
        self.assertEqual(content["status"], "validated")
        self.assertTrue(content["confirmed"])
        self.assertEqual(detail["content"]["status"], content["status"])


class ExamplesQuarantineTest(ExamplesServerMixin):
    @staticmethod
    def _change_content(root: Path) -> None:
        rows = load_jsonl(root / EXAMPLES_REL)
        rows[0]["completion"][0]["content"] = "Resposta alterada após o hash."
        write_jsonl(root / EXAMPLES_REL, rows)

    mutate = _change_content

    def test_content_divergence_is_reported_and_not_treated_as_confirmed(self) -> None:
        detail = self.api("/api/examples/EX001")["data"]
        self.assertEqual(detail["integrity"]["content"]["status"], "divergent")
        self.assertFalse(detail["integrity"]["content"]["confirmed"])
        self.assertTrue(detail["integrity"]["content"]["reasons"])
        self.assertEqual(detail["content"]["status"], "divergent")
        self.assertNotEqual(detail["integrity"]["content"]["status"], "validated")

        summary = self.api("/api/summary")["data"]
        self.assertEqual(summary["quarantine"]["count"], 1)

        # A busca textual encontra o texto alterado no conteúdo, mas a API não
        # altera o estado de correspondência por causa disso.
        payload = self.api("/api/examples?q=alterada")
        self.assertEqual(payload["data"]["total"], 1)
        self.assertEqual(payload["data"]["items"][0]["example_id"], "EX001")

        script = (UI_ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIn("Divergência no hash do conteúdo", script)
        self.assertIn("Nenhuma correspondência confirmada", script)
        self.assertIn("A inspeção permanece disponível para diagnóstico", script)


LONG_TEXT = (
    "Resposta longa com acentuação e caracteres especiais: ação, solo, água. "
    + ("Texto repetido para simular conteúdo extenso. " * 120)
    + "<script>alert('nao-executar')</script> & <b>nao-renderizar</b>"
)


class ExamplesLongContentTest(ExamplesServerMixin):
    @staticmethod
    def _long_content(root: Path) -> None:
        rows = load_jsonl(root / EXAMPLES_REL)
        rows[0]["completion"][0]["content"] = LONG_TEXT
        write_jsonl(root / EXAMPLES_REL, rows)

    mutate = _long_content

    def test_long_and_html_like_text_is_returned_verbatim(self) -> None:
        detail = self.api("/api/examples/EX001")["data"]
        self.assertEqual(detail["completion"][0]["content"], LONG_TEXT)
        self.assertIn("<script>", detail["completion"][0]["content"])
        self.assertEqual(detail["completion"][0]["role"], "assistant")

        script = (UI_ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIn("textContent", script)
        self.assertNotIn("innerHTML", script)


class ExamplesBlockHashTest(ExamplesServerMixin):
    @staticmethod
    def _diverge_factual(root: Path) -> None:
        rows = load_jsonl(root / AUDIT_REL)
        rows[0]["review"]["factual"]["content_sha256"] = "0" * 64
        write_jsonl(root / AUDIT_REL, rows)

    mutate = _diverge_factual

    def test_only_affected_dimension_is_marked(self) -> None:
        detail = self.api("/api/examples/EX001")["data"]
        self.assertEqual(detail["integrity"]["content"]["status"], "validated")
        block_hashes = detail["integrity"]["block_hashes"]
        self.assertEqual(block_hashes["status"], "divergent")
        self.assertEqual(block_hashes["divergent_dimensions"], ["factual"])
        self.assertEqual(len(detail["review"]["dimensions"]), 6)
        self.assertEqual(detail["integrity"]["effective"]["status"], "ok")


class ExamplesUiSourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = (UI_ROOT / "index.html").read_text(encoding="utf-8")
        cls.css = (UI_ROOT / "styles.css").read_text(encoding="utf-8")
        cls.script = (UI_ROOT / "app.js").read_text(encoding="utf-8")

    def test_navigation_activates_all_areas(self) -> None:
        self.assertIn('href="/exemplos"', self.html)
        self.assertIn('data-nav="examples"', self.html)
        self.assertIn('href="/fontes"', self.html)
        self.assertIn('data-nav="sources"', self.html)
        self.assertIn('href="/integridade"', self.html)
        self.assertIn('data-nav="integrity"', self.html)
        for label in ("Exemplos", "Fontes", "Integridade"):
            self.assertIn(label, self.html)
        self.assertNotIn("Fase 3B.2", self.html)
        self.assertNotIn('aria-disabled="true"', self.html)

    def test_list_uses_server_side_search_filter_sort_and_pagination(self) -> None:
        for key in (
            "q",
            "category",
            "competency_area",
            "dimension",
            "automated_status",
            "human_status",
            "editorial",
            "rights_status",
            "split",
            "example_status",
            "publication_decision",
            "eligibility_reason",
            "source",
            "sort",
            "order",
            "limit",
            "offset",
        ):
            self.assertIn('"' + key + '"', self.script, key)
        self.assertIn("/api/examples?", self.script)
        self.assertIn("buildApiListParams", self.script)
        self.assertIn('role="search"', self.html)
        self.assertIn("examples-search", self.html)
        self.assertIn("examples-filter-form", self.html)
        self.assertIn("examples-pagination", self.html)
        self.assertIn("aria-sort", self.script)
        self.assertIn("Mostrando ", self.script)
        self.assertIn("Nenhum exemplo corresponde", self.script)
        self.assertIn("A API recusou a consulta", self.script)
        self.assertIn("Consulta não concluída", self.script)

    def test_detail_covers_areas_a_to_g(self) -> None:
        for label in (
            "Pergunta",
            "Resposta",
            "Avaliação automatizada",
            "Revisão humana",
            "Estado efetivo",
            "Revisão editorial",
            "Experimental 1A",
            "Validada",
            "Publicação",
            "Direitos e risco",
            "Proveniência e integridade",
        ):
            self.assertIn(label, self.script, label)
        for label in (
            "Correspondência confirmada",
            "Não confirmado",
            "Divergência",
            "Não verificado",
        ):
            self.assertIn(label, self.script, label)
        self.assertIn("Pergunta e resposta", self.script)
        self.assertIn("Seis dimensões", self.script)
        self.assertIn("Metadados do registro", self.script)

        # Os estados não podem ser fundidos em uma única aprovação.
        self.assertIn("não representa aprovação humana", self.script)
        self.assertIn(
            "Aprovação editorial (human_review) não representa aprovação das seis dimensões",
            self.script,
        )
        self.assertIn("Risk tags sugeridas não são apresentadas como decisões aprovadas", self.script)
        self.assertNotIn("suggested_risk_tags", self.script)

    def test_automated_pass_is_not_presented_as_human_approval(self) -> None:
        self.assertIn('automated_pass: "Passou no automático"', self.script)
        self.assertIn('flag: "Sinalizado pelo automático"', self.script)
        self.assertIn('not_applicable: "Não aplicável"', self.script)
        self.assertNotIn("Automatizada aprovada", self.script)
        self.assertNotIn("Automatizada aprovado", self.script)
        self.assertNotIn("Aprovação automática", self.script)

        # A decisão editorial é outro conceito e continua rotulada como aprovada.
        self.assertIn('approved: "Aprovado"', self.script)
        self.assertIn('needs_human: "Aguarda revisão humana"', self.script)
        self.assertIn('human_approved: "Aprovação humana"', self.script)

    def test_navigation_preserves_list_context(self) -> None:
        for token in (
            "LIST_CONTEXT_KEYS",
            "buildListUrl",
            "detailUrl",
            "history.pushState",
            "popstate",
            "detail-back",
            "detail-nav",
            "#exemplo-",
            "Exemplo ",
            "offset",
            "sort",
            "order",
            "limit",
        ):
            self.assertIn(token, self.script, token)
        self.assertIn('data-internal', self.script)
        self.assertIn("function loadExampleDetail", self.script)
        self.assertIn("fetchDetailContext", self.script)

    def test_interface_is_read_only(self) -> None:
        for forbidden in (
            "Aprovar",
            "Rejeitar",
            "Corrigir",
            "Salvar nota",
            "Resolver risco",
            "Editar exemplo",
            "Excluir exemplo",
            "Remover aprovação",
        ):
            self.assertNotIn(forbidden, self.html, forbidden)
            self.assertNotIn(forbidden, self.script, forbidden)
        # A única escrita existente é a recarga do snapshot; a lista e a ficha
        # não podem emitir métodos de escrita.
        self.assertNotIn("method: \"PUT\"", self.script)
        self.assertNotIn("method: \"PATCH\"", self.script)
        self.assertNotIn("method: \"DELETE\"", self.script)
        self.assertIsNone(
            re.search(
                r"/api/examples[^\"']*[\"'][^;]{0,120}?\bmethod:\s*\"POST\"",
                self.script,
            )
        )
        self.assertIn("handleReload", self.script)
        self.assertNotIn("localStorage", self.script)
        self.assertNotIn("sessionStorage", self.script)

    def test_no_arbitrary_html_rendering(self) -> None:
        for forbidden in (
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "document.write",
            "eval(",
            "new Function",
            "dangerouslySetInnerHTML",
        ):
            self.assertNotIn(forbidden, self.script, forbidden)
        self.assertIn("textContent", self.script)
        self.assertIn("createElement", self.script)

    def test_accessibility_and_responsive_contract(self) -> None:
        self.assertIn('role="search"', self.html)
        self.assertIn("aria-live", self.html)
        self.assertIn("aria-busy", self.script)
        self.assertIn("tabindex", self.script)
        self.assertIn("Abrir a ficha do exemplo", self.script)
        self.assertIn(":focus-visible", self.css)
        self.assertIn(".record-layout", self.css)
        self.assertIn("@media (max-width: 1180px)", self.css)
        self.assertIn("@media (max-width: 960px)", self.css)
        self.assertIn("@media (max-width: 720px)", self.css)
        self.assertIn("prefers-reduced-motion", self.css)
        self.assertIn(".examples-table", self.css)
        self.assertIn(".dimension-panel", self.css)


if __name__ == "__main__":
    unittest.main()
