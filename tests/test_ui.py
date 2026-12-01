"""Testes da interface estática, do dashboard e do fluxo de recarga."""

from __future__ import annotations

import http.client
import json
import re
import tempfile
import threading
import unittest
from html.parser import HTMLParser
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
    PROJECT_ROOT,
    load_jsonl,
    make_fixture,
    write_jsonl,
)

UI_ROOT = PROJECT_ROOT / "ui"


def tree_state(root: Path) -> dict[str, tuple[int, int, str]]:
    state: dict[str, tuple[int, int, str]] = {}
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        stat = path.stat()
        state[relative] = (stat.st_size, stat.st_mtime_ns, sha256_file(path))
    return state


class TagCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str]]] = []

    def handle_starttag(self, tag: str, attrs) -> None:  # noqa: ANN001
        self.tags.append((tag, {key.lower(): value for key, value in attrs}))


class FakeClock:
    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        return self.value


class UiTestCase(unittest.TestCase):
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
        self.server = create_server(
            self.config,
            self.provider,
            port=0,
            ui_root=UI_ROOT,
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = int(self.server.server_address[1])
        self.origin = f"http://127.0.0.1:{self.port}"
        self.addCleanup(self.stop_server, self.server, self.thread)

    @staticmethod
    def stop_server(server, thread) -> None:  # noqa: ANN001
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    def request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        body: str | None = None,
    ) -> tuple[int, dict[str, str], str, object | None]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        connection.request(method, path, body=body, headers=dict(headers or {}))
        response = connection.getresponse()
        raw = response.read()
        response_headers = {key.lower(): value for key, value in response.getheaders()}
        text = raw.decode("utf-8", "replace")
        payload = None
        if "application/json" in response_headers.get("content-type", "") and text:
            payload = json.loads(text)
        connection.close()
        return response.status, response_headers, text, payload

    def get(self, path: str, **kwargs):
        return self.request("GET", path, **kwargs)

    def reload_token(self) -> str:
        status, _, _, payload = self.get("/api/reload-token")
        self.assertEqual(status, 200, payload)
        return payload["data"]["token"]

    def reload(self, *, token: str | None = None):
        return self.request(
            "POST",
            "/api/reload",
            headers={
                "Origin": self.origin,
                "X-AgroEco-Reload": token if token is not None else self.reload_token(),
            },
        )

    def start_extra_server(self, ui_root: Path):
        server = create_server(self.config, self.provider, port=0, ui_root=ui_root)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.stop_server, server, thread)
        return server, int(server.server_address[1])

    # ------------------------------------------------------------- estáticos

    def test_serves_index_css_js_and_favicon(self) -> None:
        status, headers, text, payload = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["content-type"])
        self.assertIsNone(payload)
        self.assertIn("<!DOCTYPE html>", text)
        self.assertIn("AgroEco Curator", text)
        self.assertIn("Visão geral", text)
        self.assertIn('href="/ui/styles.css"', text)
        self.assertIn('src="/ui/app.js"', text)
        self.assertIn('id="reload-button"', text)
        self.assertIn('id="conteudo"', text)

        status, headers, css, _ = self.get("/ui/styles.css")
        self.assertEqual(status, 200)
        self.assertIn("text/css", headers["content-type"])
        self.assertIn(":root", css)
        self.assertIn(":focus-visible", css)
        self.assertIn("@media (max-width: 960px)", css)

        status, headers, script, _ = self.get("/ui/app.js")
        self.assertEqual(status, 200)
        self.assertIn("text/javascript", headers["content-type"])
        self.assertIn('"use strict"', script)
        self.assertIn("textContent", script)
        self.assertIn("createElement", script)

        status, headers, svg, _ = self.get("/ui/favicon.svg")
        self.assertEqual(status, 200)
        self.assertIn("image/svg+xml", headers["content-type"])
        self.assertIn("<svg", svg)

        status, headers, body, _ = self.request("HEAD", "/")
        self.assertEqual(status, 200)
        self.assertEqual(body, "")
        self.assertGreater(int(headers["content-length"]), 0)

        status, _, _, _ = self.get("/ui/styles.css?v=1")
        self.assertEqual(status, 200)

    def test_static_headers_are_strict_but_allow_self(self) -> None:
        status, headers, _, _ = self.get("/")
        self.assertEqual(status, 200)
        csp = headers["content-security-policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("script-src 'self'", csp)
        self.assertIn("style-src 'self'", csp)
        self.assertIn("connect-src 'self'", csp)
        self.assertIn("img-src 'self'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertNotIn("unsafe-eval", csp)
        self.assertEqual(headers["x-content-type-options"], "nosniff")
        self.assertEqual(headers["x-frame-options"], "DENY")
        self.assertEqual(headers["referrer-policy"], "no-referrer")
        self.assertEqual(headers["cache-control"], "no-store")
        self.assertEqual(headers["cross-origin-resource-policy"], "same-origin")
        self.assertNotIn("access-control-allow-origin", headers)

    def test_api_routes_and_headers_are_preserved(self) -> None:
        status, headers, _, payload = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertIn("application/json", headers["content-type"])
        self.assertIn("default-src 'none'", headers["content-security-policy"])
        self.assertNotIn("script-src 'self'", headers["content-security-policy"])
        self.assertEqual(payload["data"]["counts"]["examples"], 3)
        self.assertEqual(payload["data"]["rules_version"], "0.9")

        status, _, _, payload = self.get("/api/summary")
        self.assertEqual(status, 200)
        self.assertEqual(payload["data"]["counts"]["examples"], 3)
        self.assertEqual(payload["data"]["counts"]["dimension_blocks"], 18)

        status, _, _, payload = self.request("POST", "/api/reload")
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"]["code"], "missing_reload_token")

    def test_no_directory_listing_or_arbitrary_files(self) -> None:
        for path in (
            "/ui/",
            "/ui",
            "/curator/api.py",
            "/README.md",
            "/tests/helpers.py",
            "/docs/API.md",
            "/data/pilot_1c/examples_draft.jsonl",
            "/ui/README.md",
        ):
            status, _, text, payload = self.get(path)
            self.assertEqual(status, 404, path)
            self.assertIsNotNone(payload, path)
            self.assertEqual(payload["error"]["code"], "not_found", path)
            self.assertNotIn("import hmac", text)
            self.assertNotIn("def load_snapshot", text)
            self.assertNotIn("root:", text)

    def test_rejects_traversal_and_encoded_paths(self) -> None:
        paths = (
            "/ui/../README.md",
            "/ui/../curator/api.py",
            "/ui/%2e%2e/README.md",
            "/ui/%2e%2e%2fcurator%2fapi.py",
            "/ui/..%2f..%2f..%2fetc%2fpasswd",
            "/ui/%2e%2e%5ccurator%5capi.py",
            "/ui/..%5c..%5cetc%5cpasswd",
            "/ui/%00index.html",
            "/ui/%2fetc%2fpasswd",
            "/ui//styles.css",
            "/ui/./styles.css",
            "/ui/%252e%252e/README.md",
            "/ui/index.html/..",
        )
        for path in paths:
            status, _, text, payload = self.get(path)
            self.assertEqual(status, 404, path)
            self.assertEqual(payload["error"]["code"], "not_found", path)
            self.assertNotIn("import hmac", text, path)
            self.assertNotIn("ESCAPED-CONTENT", text, path)

    def test_rejects_symlink_escape_but_serves_internal_files(self) -> None:
        ui = self.root / "ui-symlink"
        outside = self.root / "outside"
        ui.mkdir()
        outside.mkdir()
        secret = outside / "secret.css"
        secret.write_text("ESCAPED-CONTENT", encoding="utf-8")
        (ui / "index.html").write_text("<html>ok</html>", encoding="utf-8")
        (ui / "inside.css").write_text("inside-content", encoding="utf-8")
        (ui / "leak.css").symlink_to(secret)
        (ui / "linked").symlink_to(outside, target_is_directory=True)
        (ui / "alias.css").symlink_to(ui / "inside.css")

        server, port = self.start_extra_server(ui)
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            for path in ("/ui/leak.css", "/ui/linked/secret.css"):
                connection.request("GET", path)
                response = connection.getresponse()
                body = response.read().decode("utf-8", "replace")
                self.assertEqual(response.status, 404, path)
                self.assertNotIn("ESCAPED-CONTENT", body, path)
                connection.close()
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)

            connection.request("GET", "/ui/alias.css")
            response = connection.getresponse()
            body = response.read().decode("utf-8", "replace")
            self.assertEqual(response.status, 200)
            self.assertEqual(body, "inside-content")

            connection.close()
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            connection.request("GET", "/")
            response = connection.getresponse()
            body = response.read().decode("utf-8", "replace")
            self.assertEqual(response.status, 200)
            self.assertIn("ok", body)
        finally:
            connection.close()

    # --------------------------------------------------------- contrato da UI

    def test_no_external_resources(self) -> None:
        html = (UI_ROOT / "index.html").read_text(encoding="utf-8")
        css = (UI_ROOT / "styles.css").read_text(encoding="utf-8")
        script = (UI_ROOT / "app.js").read_text(encoding="utf-8")

        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", css)
        self.assertNotIn("https://", css)
        self.assertNotIn("http://", script)
        self.assertNotIn("https://", script)
        self.assertNotIn("@import", css)
        self.assertNotIn("url(http", css)
        self.assertNotIn("url(//", css)
        self.assertNotIn("//cdn", html)
        self.assertNotIn("//cdn", script)

        collector = TagCollector()
        collector.feed(html)
        for tag, attrs in collector.tags:
            for attribute in ("src", "href", "action"):
                value = attrs.get(attribute)
                if not value:
                    continue
                self.assertTrue(
                    value.startswith(("/ui/", "#", "/")),
                    f"Recurso externo em <{tag} {attribute}={value!r}>",
                )
                self.assertFalse(
                    value.startswith("//"),
                    f"Recurso protocol-relative em <{tag} {attribute}={value!r}>",
                )

    def test_no_inline_scripts_styles_or_handlers(self) -> None:
        html = (UI_ROOT / "index.html").read_text(encoding="utf-8")
        script_tags = re.findall(r"<script\b([^>]*)>", html, flags=re.IGNORECASE)
        self.assertTrue(script_tags)
        for attributes in script_tags:
            self.assertIn("src=", attributes)
        self.assertNotRegex(html, r"<style\b")
        self.assertIsNone(
            re.search(r"\son[a-z]+\s*=", html, flags=re.IGNORECASE)
        )
        self.assertIn('src="/ui/app.js"', html)
        self.assertIn('defer', html)

    def test_no_dynamic_html_injection(self) -> None:
        script = (UI_ROOT / "app.js").read_text(encoding="utf-8")
        for forbidden in (
            "innerHTML",
            "outerHTML",
            "insertAdjacentHTML",
            "document.write",
            "eval(",
            "new Function",
            "dangerouslySetInnerHTML",
        ):
            self.assertNotIn(forbidden, script, forbidden)
        self.assertIn("textContent", script)
        self.assertIn("createElement", script)

    def test_dashboard_consumes_real_endpoints_and_implements_reload(self) -> None:
        script = (UI_ROOT / "app.js").read_text(encoding="utf-8")
        html = (UI_ROOT / "index.html").read_text(encoding="utf-8")
        for endpoint in (
            "/api/health",
            "/api/meta",
            "/api/summary",
            "/api/integrity",
            "/api/reload-token",
            "/api/reload",
        ):
            self.assertIn(endpoint, script)
        self.assertIn("X-AgroEco-Reload", script)
        for status in ("409", "422", "429"):
            self.assertIn(status, script)
        self.assertIn("Correspondência confirmada", script)
        self.assertIn("não equivale a aprovação humana", html)
        self.assertIn("independente da decisão editorial", html)
        self.assertIn("needs_human", script)
        self.assertIn("eligible_for_1a", script)

    def test_dashboard_does_not_hardcode_dataset_counts(self) -> None:
        script = (UI_ROOT / "app.js").read_text(encoding="utf-8")
        for value in ("60", "360", "136", "308", "115", "27", "21"):
            self.assertIsNone(
                re.search(r"(?<![\w.])" + value + r"(?![\w.])", script),
                f"Contagem fixa suspeita no JavaScript: {value}",
            )
        for identifier in ("EX001", "PDF-001", "PDF-092"):
            self.assertNotIn(identifier, script)

    def test_loading_error_and_accessibility_contract(self) -> None:
        html = (UI_ROOT / "index.html").read_text(encoding="utf-8")
        css = (UI_ROOT / "styles.css").read_text(encoding="utf-8")
        script = (UI_ROOT / "app.js").read_text(encoding="utf-8")

        self.assertIn('lang="pt-BR"', html)
        self.assertIn('class="skip-link"', html)
        self.assertIn('href="#conteudo"', html)
        self.assertIn('id="conteudo"', html)
        self.assertIn('tabindex="-1"', html)
        self.assertIn('aria-current="page"', html)
        for nav in ("overview", "examples", "sources", "integrity"):
            self.assertIn('data-nav="' + nav + '"', html)
        self.assertIn('aria-live="polite"', html)
        self.assertIn('aria-label="Navegação principal"', html)
        self.assertIn('type="button"', html)
        self.assertIn(":focus-visible", css)
        self.assertIn("@media (max-width: 720px)", css)
        self.assertIn('aria-busy', script)
        self.assertIn('role: settings.tone === "danger" ? "alert" : "status"', script)
        self.assertIn("Carregando", script)
        self.assertIn("Tentar novamente", script)
        self.assertIn("Falha na recarga", script)
        self.assertIn("Uso no piloto não implica elegibilidade", script)

    # --------------------------------------------------------------- recarga

    def test_reload_flow_updates_indicators(self) -> None:
        rows = load_jsonl(self.root / CATALOG_REL)
        extra = dict(rows[0])
        extra.update(
            {
                "source_id": "PDF-002",
                "title": "Fonte extra para recarga",
                "rights_status": "cleared_with_attribution",
                "eligible_for_1a": self.fixture.rules.module.eligible_for_1a(
                    "cleared_with_attribution"
                ),
            }
        )
        write_jsonl(self.root / CATALOG_REL, [*rows, extra])

        status, _, _, before = self.get("/api/summary")
        self.assertEqual(status, 200)
        self.assertEqual(before["data"]["sources"]["catalog_total"], 1)
        self.assertEqual(before["meta"]["snapshot_id"], 1)

        token = self.reload_token()
        status, _, _, payload = self.reload(token=token)
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["snapshot_id"], 2)
        self.assertEqual(payload["data"]["previous_snapshot_id"], 1)

        status, _, _, after = self.get("/api/summary")
        self.assertEqual(status, 200)
        self.assertEqual(after["meta"]["snapshot_id"], 2)
        self.assertEqual(after["data"]["sources"]["catalog_total"], 2)
        self.assertEqual(after["data"]["sources"]["unused"], 1)

    def test_reload_failure_preserves_previous_snapshot(self) -> None:
        status, _, _, before = self.get("/api/summary")
        self.assertEqual(status, 200)
        self.assertEqual(before["data"]["counts"]["examples"], 3)
        self.assertEqual(before["meta"]["snapshot_id"], 1)

        with (self.root / AUDIT_REL).open("a", encoding="utf-8") as handle:
            handle.write("{invalido\n")

        status, _, _, payload = self.reload()
        self.assertEqual(status, 422)
        self.assertEqual(payload["error"]["code"], "reload_validation_failed")
        self.assertEqual(payload["meta"]["snapshot_id"], 1)
        self.assertTrue(payload["error"]["details"]["errors"])

        status, _, _, after = self.get("/api/summary")
        self.assertEqual(status, 200)
        self.assertEqual(after["meta"]["snapshot_id"], 1)
        self.assertEqual(after["data"]["counts"]["examples"], 3)

        status, _, _, health = self.get("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(health["data"]["snapshot_id"], 1)
        self.assertEqual(health["data"]["reload_status"], "failed")
        self.assertEqual(
            health["data"]["last_error"]["code"], "reload_validation_failed"
        )

    def test_reload_cooldown_returns_429(self) -> None:
        clock = FakeClock()
        provider = SnapshotProvider(
            self.config,
            load_snapshot(self.config),
            cooldown_seconds=1.0,
            clock=clock,
        )
        self.server.provider = provider
        token = self.reload_token()

        status, _, _, payload = self.reload(token=token)
        self.assertEqual(status, 200, payload)

        status, headers, _, payload = self.reload(token=token)
        self.assertEqual(status, 429)
        self.assertEqual(payload["error"]["code"], "reload_cooldown")
        self.assertIn("retry-after", headers)
        self.assertEqual(payload["meta"]["snapshot_id"], 2)

        clock.value += 1.1
        status, _, _, payload = self.reload(token=token)
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload["data"]["snapshot_id"], 3)

    def test_ui_requests_do_not_write_fixture_files(self) -> None:
        before = tree_state(self.root)
        for path in (
            "/",
            "/ui/styles.css",
            "/ui/app.js",
            "/ui/favicon.svg",
            "/api/health",
            "/api/meta",
            "/api/summary",
            "/api/integrity",
        ):
            status, _, _, _ = self.get(path)
            self.assertEqual(status, 200, path)
        status, _, _, _ = self.reload()
        self.assertEqual(status, 200)
        after = tree_state(self.root)
        self.assertEqual(before, after)


class RealBaseUiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not BASE_ROOT.is_dir() or not (BASE_ROOT / "scripts" / "schema_rules.py").is_file():
            raise unittest.SkipTest("Base real não encontrada")

    def test_real_base_ui_and_static_are_read_only(self) -> None:
        before = tree_state(BASE_ROOT)
        config = Config(BASE_ROOT)
        provider = SnapshotProvider(
            config,
            load_snapshot(config),
            cooldown_seconds=0.0,
        )
        server = create_server(config, provider, port=0, ui_root=UI_ROOT)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = int(server.server_address[1])
        origin = f"http://127.0.0.1:{port}"
        try:
            def request(method: str, path: str, *, headers=None):
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
                connection.request(method, path, headers=dict(headers or {}))
                response = connection.getresponse()
                raw = response.read()
                content_type = response.getheader("Content-Type", "")
                response_headers = {
                    key.lower(): value for key, value in response.getheaders()
                }
                connection.close()
                text = raw.decode("utf-8", "replace")
                payload = (
                    json.loads(text)
                    if "application/json" in content_type and text
                    else None
                )
                return response.status, response_headers, text, payload

            status, headers, html, _ = request("GET", "/")
            self.assertEqual(status, 200)
            self.assertIn("text/html", headers["content-type"])
            self.assertIn("AgroEco Curator", html)

            for path in ("/exemplos", "/exemplos/EX011", "/exemplos/"):
                status, headers, page, _ = request("GET", path)
                self.assertEqual(status, 200, path)
                self.assertIn("text/html", headers["content-type"], path)
                self.assertIn("AgroEco Curator", page, path)

            status, _, _, examples = request("GET", "/api/examples?limit=2")
            self.assertEqual(status, 200)
            self.assertEqual(examples["data"]["total"], 60)
            self.assertEqual(len(examples["data"]["items"]), 2)
            status, _, _, detail = request("GET", "/api/examples/EX011")
            self.assertEqual(status, 200)
            self.assertEqual(detail["data"]["example_id"], "EX011")
            self.assertEqual(len(detail["data"]["review"]["dimensions"]), 6)

            for asset in ("/ui/styles.css", "/ui/app.js", "/ui/favicon.svg"):
                status, _, _, _ = request("GET", asset)
                self.assertEqual(status, 200, asset)

            status, _, _, summary = request("GET", "/api/summary")
            self.assertEqual(status, 200)
            self.assertEqual(summary["data"]["counts"]["examples"], 60)
            self.assertEqual(summary["data"]["counts"]["dimension_blocks"], 360)
            self.assertEqual(summary["data"]["sources"]["catalog_total"], 136)
            self.assertEqual(summary["data"]["sources"]["used_by_pilot"], 21)
            self.assertEqual(summary["data"]["sources"]["eligible_for_1a"], 27)

            status, _, _, state = request("GET", "/api/reload-token")
            self.assertEqual(status, 200)
            token = state["data"]["token"]
            status, _, _, reloaded = request(
                "POST",
                "/api/reload",
                headers={
                    "Origin": origin,
                    "X-AgroEco-Reload": token,
                },
            )
            self.assertEqual(status, 200, reloaded)
            self.assertEqual(reloaded["data"]["snapshot_id"], 2)

            status, _, _, after = request("GET", "/api/summary")
            self.assertEqual(status, 200)
            self.assertEqual(after["meta"]["snapshot_id"], 2)
            self.assertEqual(after["data"]["counts"]["examples"], 60)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

        after = tree_state(BASE_ROOT)
        self.assertEqual(before, after, "A interface modificou arquivos da Base real.")


if __name__ == "__main__":
    unittest.main()
