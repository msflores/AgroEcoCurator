"""Testes da API HTTP somente leitura e da recarga do snapshot."""

from __future__ import annotations

import http.client
import json
import tempfile
import threading
import unittest
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from curator.api import create_server
from curator.config import Config
from curator.integrity import sha256_file
from curator.loader import load_snapshot
from curator.provider import SnapshotProvider
from tests.helpers import (
    AUDIT_REL,
    BASE_ROOT,
    CATALOG_REL,
    EXAMPLES_REL,
    load_jsonl,
    make_fixture,
    write_jsonl,
)


def tree_state(root: Path) -> dict[str, tuple[int, int, str]]:
    state: dict[str, tuple[int, int, str]] = {}
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        stat = path.stat()
        state[relative] = (stat.st_size, stat.st_mtime_ns, sha256_file(path))
    return state


class FakeClock:
    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        return self.value


class ApiTestCase(unittest.TestCase):
    num_examples = 3

    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.fixture = make_fixture(self.root, num_examples=self.num_examples)
        self.config = Config(self.root)
        self.provider = SnapshotProvider(
            self.config,
            load_snapshot(self.config),
            cooldown_seconds=0.0,
        )
        self.server = create_server(self.config, self.provider, port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = int(self.server.server_address[1])
        self.origin = f"http://127.0.0.1:{self.port}"
        self.addCleanup(self._stop_server)

    def _stop_server(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        body: str | None = None,
        host: str | None = None,
    ) -> tuple[int, dict[str, str], dict | None]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        request_headers = dict(headers or {})
        if host is not None:
            request_headers["Host"] = host
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        raw = response.read()
        response_headers = {key.lower(): value for key, value in response.getheaders()}
        connection.close()
        payload = json.loads(raw.decode("utf-8")) if raw else None
        return response.status, response_headers, payload

    def get_json(self, path: str, *, headers: dict[str, str] | None = None):
        return self.request("GET", path, headers=headers)

    def reload(self, *, headers: dict[str, str] | None = None, body: str | None = None):
        token_headers = {
            "Origin": self.origin,
            "X-AgroEco-Reload": self.server.provider.csrf_token,
        }
        if headers:
            token_headers.update(headers)
        return self.request("POST", "/api/reload", headers=token_headers, body=body)

    def assert_no_absolute_path(self, payload) -> None:
        serialized = json.dumps(payload, ensure_ascii=False)
        self.assertNotIn(str(self.root), serialized)
        self.assertNotIn(str(self.root.resolve()), serialized)

    # ---------------------------------------------------------------- leitura

    def test_health_meta_summary_integrity(self) -> None:
        for path in ("/api/health", "/api/meta", "/api/summary", "/api/integrity"):
            status, headers, payload = self.get_json(path)
            self.assertEqual(status, 200, payload)
            self.assertIn("data", payload)
            self.assertIn("meta", payload)
            self.assertIsNone(payload["error"])
            self.assertEqual(payload["meta"]["snapshot_id"], 1)
            self.assertEqual(payload["meta"]["rules_version"], "0.9")
            self.assert_no_absolute_path(payload)
            self.assertNotIn("access-control-allow-origin", headers)

        status, _, payload = self.get_json("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["counts"]["examples"], 3)
        self.assertEqual(payload["data"]["status"], "ok")

        status, _, payload = self.get_json("/api/summary")
        self.assertEqual(payload["data"]["counts"]["examples"], 3)
        self.assertEqual(payload["data"]["counts"]["dimension_blocks"], 18)
        self.assertEqual(payload["data"]["counts"]["dimensions_per_example"], 6)
        self.assertIn("automated", payload["data"]["reviews"])
        self.assertIn("human", payload["data"]["reviews"])
        self.assertIn("by_dimension", payload["data"]["reviews"])
        self.assertIn("training", payload["data"]["eligibility"])
        self.assertIn("publication", payload["data"]["eligibility"])

        status, _, payload = self.get_json("/api/integrity")
        self.assertEqual(payload["data"]["checks"]["content"]["ok"], 3)
        self.assertEqual(payload["data"]["checks"]["blocks"]["ok"], 18)
        self.assertEqual(payload["data"]["quarantine"], [])

    def test_examples_list_preview_and_detail(self) -> None:
        status, _, payload = self.get_json("/api/examples?limit=2&offset=1&sort=example_id")
        self.assertEqual(status, 200)
        data = payload["data"]
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["limit"], 2)
        self.assertEqual(data["offset"], 1)
        self.assertEqual([item["example_id"] for item in data["items"]], ["EX002", "EX003"])
        for item in data["items"]:
            self.assertIn("question_preview", item)
            self.assertNotIn("prompt", item)
            self.assertNotIn("completion", item)
            self.assertNotIn("evidence", json.dumps(item))
            self.assertEqual(item["content"]["status"], "validated")
            self.assertTrue(item["content"]["confirmed"])

        status, _, payload = self.get_json("/api/examples/EX001")
        self.assertEqual(status, 200)
        detail = payload["data"]
        self.assertEqual(detail["example_id"], "EX001")
        self.assertEqual(detail["prompt"][0]["role"], "user")
        self.assertEqual(detail["completion"][0]["role"], "assistant")
        self.assertIn("Pergunta sintética 1?", detail["prompt"][0]["content"])
        self.assertEqual(len(detail["review"]["dimensions"]), 6)
        self.assertIn("automated", detail["review"]["dimensions"]["factual"])
        self.assertIn("human", detail["review"]["dimensions"]["factual"])
        self.assertEqual(
            detail["review"]["dimensions"]["factual"]["human"]["status"], "pending"
        )
        self.assertEqual(detail["review"]["dimensions"]["factual"]["automated"]["status"], "pass")
        self.assertIn("editorial_review", detail)
        self.assertIn("eligibility", detail)
        self.assertIn("sources", detail)
        self.assertEqual(detail["sources"][0]["source_id"], "PDF-001")
        self.assertIn("reference", detail["sources"][0])
        self.assertNotIn("original_ref", json.dumps(detail))
        self.assert_no_absolute_path(payload)

    def test_examples_search_filter_sort_and_pagination(self) -> None:
        audits = load_jsonl(self.root / AUDIT_REL)
        for audit, category in zip(audits, ("A", "B", "C")):
            audit["category"] = category
        write_jsonl(self.root / AUDIT_REL, audits)
        self.fixture.write_manifest()
        self.provider.reload()

        status, _, payload = self.get_json("/api/examples?category=B")
        self.assertEqual(status, 200)
        self.assertEqual([i["example_id"] for i in payload["data"]["items"]], ["EX002"])

        status, _, payload = self.get_json("/api/examples?q=sintetica")
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["total"], 3)

        status, _, payload = self.get_json(
            "/api/examples?dimension=legal&human_status=pending"
        )
        self.assertEqual(payload["data"]["total"], 3)

        status, _, payload = self.get_json(
            "/api/examples?dimension=legal&automated_status=not_applicable"
        )
        self.assertEqual(payload["data"]["total"], 0)

        status, _, payload = self.get_json("/api/examples?eligibility_reason=split_pilot_review")
        self.assertEqual(payload["data"]["total"], 3)

        status, _, payload = self.get_json("/api/examples?eligibility_profile=publication&eligibility_status=blocked")
        self.assertEqual(payload["data"]["total"], 3)

        status, _, payload = self.get_json("/api/examples?source=PDF-001")
        self.assertEqual(payload["data"]["total"], 3)

        status, _, payload = self.get_json("/api/examples?content_status=validated")
        self.assertEqual(payload["data"]["total"], 3)

        status, _, payload = self.get_json("/api/examples?sort=category&order=desc")
        self.assertEqual(
            [i["category"] for i in payload["data"]["items"]], ["C", "B", "A"]
        )

        status, _, payload = self.get_json("/api/examples?sort=category&limit=1&offset=1")
        self.assertEqual([i["category"] for i in payload["data"]["items"]], ["B"])

        for query in (
            "limit=0",
            "limit=201",
            "offset=-1",
            "limit=abc",
            "sort=nope",
            "dimension=nope",
            "unknown=1",
            "limit=1&limit=2",
        ):
            status, _, payload = self.get_json(f"/api/examples?{query}")
            self.assertEqual(status, 400, query)
            self.assertIsNotNone(payload["error"]["code"])

    def test_sources_list_detail_and_filters(self) -> None:
        rows = load_jsonl(self.root / CATALOG_REL)
        extra_eligible = dict(rows[0])
        extra_eligible.update(
            {
                "source_id": "PDF-999",
                "title": "Fonte extra elegível",
                "rights_status": "cleared_with_attribution",
                "eligible_for_1a": self.fixture.rules.module.eligible_for_1a(
                    "cleared_with_attribution"
                ),
            }
        )
        extra_ineligible = dict(rows[0])
        extra_ineligible.update(
            {
                "source_id": "PDF-998",
                "title": "Fonte extra pendente",
                "rights_status": "pending",
                "eligible_for_1a": self.fixture.rules.module.eligible_for_1a("pending"),
            }
        )
        write_jsonl(self.root / CATALOG_REL, [*rows, extra_eligible, extra_ineligible])
        self.provider.reload()

        status, _, payload = self.get_json("/api/sources?limit=10")
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["total"], 3)
        self.assertNotIn("original_ref", json.dumps(payload))
        used = {i["source_id"]: i["used_by_pilot"] for i in payload["data"]["items"]}
        self.assertTrue(used["PDF-001"])
        self.assertFalse(used["PDF-999"])

        status, _, payload = self.get_json("/api/sources?used_by_pilot=true")
        self.assertEqual([i["source_id"] for i in payload["data"]["items"]], ["PDF-001"])

        status, _, payload = self.get_json("/api/sources?used_by_pilot=false")
        self.assertEqual(payload["data"]["total"], 2)

        status, _, payload = self.get_json("/api/sources?eligible_for_1a=true")
        self.assertEqual({i["source_id"] for i in payload["data"]["items"]}, {"PDF-001", "PDF-999"})

        status, _, payload = self.get_json("/api/sources?q=pendente")
        self.assertEqual([i["source_id"] for i in payload["data"]["items"]], ["PDF-998"])

        status, _, payload = self.get_json("/api/sources?sort=source_id&order=desc")
        self.assertEqual(
            [i["source_id"] for i in payload["data"]["items"]],
            ["PDF-999", "PDF-998", "PDF-001"],
        )

        status, _, payload = self.get_json("/api/sources/PDF-001")
        self.assertEqual(status, 200)
        detail = payload["data"]
        self.assertEqual(detail["related_examples_count"], 3)
        self.assertEqual(len(detail["related_examples"]), 3)
        self.assertIn("integrity", detail)
        self.assertNotIn("original_ref", json.dumps(detail))
        self.assert_no_absolute_path(payload)

        for query in (
            "eligible_for_1a=maybe",
            "used_by_pilot=maybe",
            "sort=nope",
            "unknown=1",
        ):
            status, _, payload = self.get_json(f"/api/sources?{query}")
            self.assertEqual(status, 400, query)

    def test_invalid_routes_ids_and_methods(self) -> None:
        status, _, payload = self.get_json("/api/examples/NOPE")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["code"], "example_not_found")

        status, _, payload = self.get_json("/api/sources/NOPE")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["code"], "source_not_found")

        status, _, payload = self.get_json("/api/nope")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"]["code"], "not_found")

        status, headers, payload = self.request("POST", "/api/examples")
        self.assertEqual(status, 405)
        self.assertEqual(payload["error"]["code"], "method_not_allowed")
        self.assertIn("GET", headers["allow"])

        status, headers, payload = self.get_json("/api/reload")
        self.assertEqual(status, 405)
        self.assertIn("POST", headers["allow"])

        status, headers, payload = self.request("OPTIONS", "/api/health")
        self.assertEqual(status, 405)
        self.assertNotIn("access-control-allow-origin", headers)
        self.assertIn("GET", headers["allow"])

        status, headers, payload = self.request("PUT", "/api/health")
        self.assertEqual(status, 405)
        self.assertEqual(payload["error"]["code"], "method_not_allowed")

        status, headers, payload = self.request("HEAD", "/api/health")
        self.assertEqual(status, 200)
        self.assertIsNone(payload)
        self.assertGreater(int(headers["content-length"]), 0)

        status, _, payload = self.get_json("/api/examples/EX001?x=1")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "unexpected_query")

        status, _, payload = self.get_json("/api/examples/%2e%2e")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid_identifier")

        status, _, payload = self.request(
            "POST",
            "/api/reload?x=1",
            headers={
                "Origin": self.origin,
                "X-AgroEco-Reload": self.provider.csrf_token,
            },
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "reload_query_not_allowed")

        status, _, payload = self.request(
            "POST",
            "/api/reload/extra",
            headers={
                "Origin": self.origin,
                "X-AgroEco-Reload": self.provider.csrf_token,
            },
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "reload_path_not_allowed")

        status, _, payload = self.request(
            "POST",
            "/api/reload",
            headers={
                "Origin": self.origin,
                "X-AgroEco-Reload": self.provider.csrf_token,
            },
            body="x",
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "reload_body_not_allowed")

        status, _, payload = self.request(
            "POST",
            "/api/reload",
            headers={
                "Origin": self.origin,
                "X-AgroEco-Reload": self.provider.csrf_token,
            },
            body="x" * 2000,
        )
        self.assertEqual(status, 413)
        self.assertEqual(payload["error"]["code"], "reload_body_too_large")

    def test_csrf_origin_host_and_security_headers(self) -> None:
        status, _, payload = self.request("POST", "/api/reload")
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "missing_reload_token")

        status, _, payload = self.request(
            "POST",
            "/api/reload",
            headers={"Origin": self.origin, "X-AgroEco-Reload": "errado"},
        )
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "invalid_reload_token")

        status, _, payload = self.get_json(
            "/api/health", headers={"Origin": "http://evil.example"}
        )
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "invalid_origin")

        status, _, payload = self.get_json(
            "/api/health", headers={"Sec-Fetch-Site": "cross-site"}
        )
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "invalid_fetch_site")

        status, _, payload = self.get_json(
            "/api/health", headers={"Sec-Fetch-Site": "same-origin"}
        )
        self.assertEqual(status, 200)

        status, _, payload = self.request(
            "GET",
            "/api/health",
            host=f"evil.example:{self.port}",
        )
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid_host")

        status, _, payload = self.request(
            "GET",
            "/api/health",
            host=f"localhost:{self.port}",
        )
        self.assertEqual(status, 200)

        status, headers, _ = self.get_json("/api/health")
        self.assertEqual(status, 200)
        self.assertNotIn("access-control-allow-origin", headers)
        self.assertEqual(headers["x-content-type-options"], "nosniff")
        self.assertEqual(headers["x-frame-options"], "DENY")
        self.assertEqual(headers["referrer-policy"], "no-referrer")
        self.assertIn("default-src 'none'", headers["content-security-policy"])
        self.assertEqual(headers["cache-control"], "no-store")

        token_status, _, token_payload = self.get_json("/api/reload-token")
        self.assertEqual(token_status, 200)
        self.assertEqual(token_payload["data"]["header"], "X-AgroEco-Reload")
        self.assertEqual(token_payload["data"]["token"], self.provider.csrf_token)

    def test_quarantined_content_is_marked_unconfirmed(self) -> None:
        examples = load_jsonl(self.root / EXAMPLES_REL)
        examples[0]["completion"][0]["content"] = "Resposta alterada após a auditoria."
        write_jsonl(self.root / EXAMPLES_REL, examples)
        self.fixture.write_manifest()

        status, _, payload = self.reload()
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["snapshot_id"], 2)

        status, _, payload = self.get_json("/api/examples/EX001")
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["content"]["status"], "divergent")
        self.assertFalse(payload["data"]["content"]["confirmed"])
        self.assertIn("hash de conteúdo divergente", payload["data"]["content"]["reasons"])

        status, _, payload = self.get_json("/api/examples?content_status=divergent")
        self.assertEqual(payload["data"]["total"], 1)
        item = payload["data"]["items"][0]
        self.assertFalse(item["content"]["confirmed"])
        self.assertEqual(item["content"]["status"], "divergent")

        status, _, payload = self.get_json("/api/integrity")
        self.assertEqual(payload["data"]["quarantine"][0]["example_id"], "EX001")
        self.assertTrue(payload["data"]["degraded"])

    def test_block_hash_divergence_is_exposed_per_dimension(self) -> None:
        audits = load_jsonl(self.root / AUDIT_REL)
        audits[0]["review"]["factual"]["content_sha256"] = "0" * 64
        write_jsonl(self.root / AUDIT_REL, audits)
        self.fixture.write_manifest()

        status, _, payload = self.reload()
        self.assertEqual(status, 200, payload)

        status, _, payload = self.get_json("/api/examples/EX001")
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["content"]["status"], "validated")
        self.assertEqual(payload["data"]["integrity"]["block_hashes"]["status"], "divergent")
        self.assertEqual(
            payload["data"]["integrity"]["block_hashes"]["divergent_dimensions"],
            ["factual"],
        )

        status, _, payload = self.get_json("/api/integrity")
        self.assertIn(
            {"example_id": "EX001", "dimension": "factual"},
            payload["data"]["divergent_dimensions"],
        )

    def test_reload_success_cooldown_and_snapshot_id(self) -> None:
        clock = FakeClock()
        provider = SnapshotProvider(
            self.config,
            load_snapshot(self.config),
            cooldown_seconds=1.0,
            clock=clock,
        )
        self.server.provider = provider

        status, _, payload = self.reload()
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["snapshot_id"], 2)
        self.assertEqual(payload["data"]["previous_snapshot_id"], 1)
        self.assertEqual(payload["meta"]["snapshot_id"], 2)
        self.assertEqual(payload["data"]["reload_status"], "ok")

        status, _, payload = self.get_json("/api/meta")
        self.assertEqual(payload["meta"]["snapshot_id"], 2)
        self.assertEqual(payload["data"]["snapshot_id"], 2)

        status, headers, payload = self.reload()
        self.assertEqual(status, 429)
        self.assertEqual(payload["error"]["code"], "reload_cooldown")
        self.assertIn("retry-after", headers)
        self.assertEqual(payload["meta"]["snapshot_id"], 2)

        clock.value += 1.1
        status, _, payload = self.reload()
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["snapshot_id"], 3)

    def test_reload_failure_keeps_previous_snapshot(self) -> None:
        status, _, before = self.get_json("/api/examples")
        self.assertEqual(before["data"]["total"], 3)

        with (self.root / AUDIT_REL).open("a", encoding="utf-8") as handle:
            handle.write("{invalido\n")

        status, _, payload = self.reload()
        self.assertEqual(status, 422)
        self.assertEqual(payload["error"]["code"], "reload_validation_failed")
        self.assertEqual(payload["meta"]["snapshot_id"], 1)
        self.assertTrue(payload["error"]["details"]["errors"])
        self.assert_no_absolute_path(payload)

        status, _, after = self.get_json("/api/examples")
        self.assertEqual(status, 200)
        self.assertEqual(after["data"]["total"], 3)
        self.assertEqual(after["meta"]["snapshot_id"], 1)

        status, _, health = self.get_json("/api/health")
        self.assertEqual(health["data"]["snapshot_id"], 1)
        self.assertEqual(health["data"]["reload_status"], "failed")
        self.assertEqual(health["data"]["last_error"]["code"], "reload_validation_failed")

    def test_reload_busy(self) -> None:
        started = threading.Event()
        release = threading.Event()

        def slow_loader(config: Config):
            started.set()
            if not release.wait(5):
                raise RuntimeError("timeout no teste")
            return load_snapshot(config)

        provider = SnapshotProvider(
            self.config,
            load_snapshot(self.config),
            loader=slow_loader,
            cooldown_seconds=0.0,
        )
        self.server.provider = provider
        result: dict[str, tuple[int, dict, dict | None]] = {}

        def first_reload() -> None:
            result["first"] = self.reload()

        thread = threading.Thread(target=first_reload, daemon=True)
        thread.start()
        try:
            self.assertTrue(started.wait(5))
            status, _, payload = self.reload()
            self.assertEqual(status, 409)
            self.assertEqual(payload["error"]["code"], "reload_busy")
            self.assertEqual(payload["meta"]["snapshot_id"], 1)
        finally:
            release.set()
            thread.join(timeout=5)

        status, _, payload = result["first"]
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["snapshot_id"], 2)

    def test_snapshot_handles_are_atomic(self) -> None:
        initial = load_snapshot(self.config)
        second = replace(initial, loaded_at=initial.loaded_at + timedelta(seconds=10))
        started = threading.Event()
        release = threading.Event()

        def slow_loader(config: Config):
            started.set()
            if not release.wait(5):
                raise RuntimeError("timeout no teste")
            return second

        provider = SnapshotProvider(
            self.config,
            initial,
            loader=slow_loader,
            cooldown_seconds=0.0,
        )
        thread = threading.Thread(target=provider.reload, daemon=True)
        thread.start()
        self.assertTrue(started.wait(5))

        during = [provider.get() for _ in range(500)]
        for handle in during:
            self.assertEqual(handle.snapshot_id, 1)
            self.assertEqual(handle.snapshot.loaded_at, initial.loaded_at)

        release.set()
        thread.join(timeout=5)
        after = [provider.get() for _ in range(500)]
        for handle in after:
            self.assertEqual(handle.snapshot_id, 2)
            self.assertEqual(handle.snapshot.loaded_at, second.loaded_at)

    def test_does_not_serve_pdfs_or_excerpts(self) -> None:
        for path in (
            "/data/legislacao/portaria_mapa_52_2021.pdf",
            "/data/review/excerpts/qualquer.txt",
            "/data/pilot_1c/examples_draft.jsonl",
            "/prompts/system_agroeco_v0.2.md",
        ):
            status, _, payload = self.get_json(path)
            self.assertEqual(status, 404, path)
            self.assertEqual(payload["error"]["code"], "not_found")

        status, _, payload = self.get_json("/api/sources/PDF-001")
        self.assertEqual(status, 200)
        self.assertNotIn("original_ref", json.dumps(payload))
        self.assertNotIn(".pdf", json.dumps(payload["data"]).lower())

    def test_api_does_not_write_fixture_files(self) -> None:
        before = tree_state(self.root)
        self.get_json("/api/health")
        self.get_json("/api/examples?limit=2")
        self.get_json("/api/examples/EX001")
        self.get_json("/api/sources/PDF-001")
        self.get_json("/api/integrity")
        status, _, _ = self.reload()
        self.assertEqual(status, 200)
        after = tree_state(self.root)
        self.assertEqual(before, after)


class RealBaseApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not BASE_ROOT.is_dir() or not (BASE_ROOT / "scripts" / "schema_rules.py").is_file():
            raise unittest.SkipTest("Base real não encontrada")

    def test_real_base_api_is_read_only(self) -> None:
        before = tree_state(BASE_ROOT)
        config = Config(BASE_ROOT)
        provider = SnapshotProvider(
            config,
            load_snapshot(config),
            cooldown_seconds=0.0,
        )
        server = create_server(config, provider, port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = int(server.server_address[1])
        try:
            def request(method: str, path: str, *, headers=None, body=None):
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                connection.request(method, path, body=body, headers=dict(headers or {}))
                response = connection.getresponse()
                raw = response.read()
                response_headers = {
                    key.lower(): value for key, value in response.getheaders()
                }
                connection.close()
                return response.status, response_headers, json.loads(raw.decode("utf-8"))

            origin = f"http://127.0.0.1:{port}"
            status, _, health = request("GET", "/api/health")
            self.assertEqual(status, 200)
            self.assertEqual(health["data"]["counts"]["examples"], 60)
            self.assertEqual(health["data"]["counts"]["sources"], 136)
            self.assertEqual(health["data"]["rules_version"], "0.9")

            status, _, summary = request("GET", "/api/summary")
            self.assertEqual(status, 200)
            self.assertEqual(summary["data"]["sources"]["eligible_for_1a"], 27)
            self.assertEqual(summary["data"]["sources"]["used_by_pilot"], 21)

            status, _, integrity = request("GET", "/api/integrity")
            self.assertEqual(status, 200)
            self.assertEqual(integrity["data"]["checks"]["content"]["ok"], 60)
            self.assertEqual(integrity["data"]["checks"]["blocks"]["ok"], 360)

            status, _, examples = request("GET", "/api/examples?limit=5")
            self.assertEqual(status, 200)
            self.assertEqual(examples["data"]["total"], 60)
            self.assertEqual(len(examples["data"]["items"]), 5)

            status, _, detail = request("GET", "/api/examples/EX001")
            self.assertEqual(status, 200)
            self.assertEqual(detail["data"]["example_id"], "EX001")
            self.assertEqual(len(detail["data"]["review"]["dimensions"]), 6)

            status, _, source = request("GET", "/api/sources/PDF-092")
            self.assertEqual(status, 200)
            self.assertEqual(source["data"]["source_id"], "PDF-092")
            self.assertNotIn("original_ref", json.dumps(source))

            status, _, reloaded = request(
                "POST",
                "/api/reload",
                headers={
                    "Origin": origin,
                    "X-AgroEco-Reload": provider.csrf_token,
                },
            )
            self.assertEqual(status, 200, reloaded)
            self.assertEqual(reloaded["data"]["snapshot_id"], 2)

            for _, _, payload in (
                ("health", 0, health),
                ("summary", 0, summary),
                ("integrity", 0, integrity),
                ("examples", 0, examples),
                ("detail", 0, detail),
                ("source", 0, source),
                ("reload", 0, reloaded),
            ):
                self.assertNotIn(str(BASE_ROOT), json.dumps(payload, ensure_ascii=False))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        after = tree_state(BASE_ROOT)
        self.assertEqual(before, after, "A API modificou arquivos da Base real.")


if __name__ == "__main__":
    unittest.main()
