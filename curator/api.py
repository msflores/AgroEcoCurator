"""API HTTP local, somente leitura, sobre o snapshot em memória."""

from __future__ import annotations

import argparse
import hmac
import json
import math
import re
import sys
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from curator import __version__
from curator.config import Config, ConfigError, load_config
from curator.issues import SnapshotBuildError
from curator.loader import load_snapshot
from curator.provider import (
    ReloadBusy,
    ReloadCooldown,
    ReloadState,
    ReloadUnexpected,
    ReloadValidationFailed,
    SnapshotHandle,
    SnapshotProvider,
)
from curator.query import (
    EXAMPLE_PARAMS,
    EXAMPLE_SORT_FIELDS,
    SOURCE_PARAMS,
    SOURCE_SORT_FIELDS,
    QueryError,
    filter_examples,
    filter_sources,
    parse_pagination,
    parse_params,
    parse_sort,
    sort_examples,
    sort_sources,
)
from curator.report import render_failure
from curator.serializers import (
    build_source_usage,
    envelope,
    example_detail,
    example_list_item,
    health_payload,
    integrity_payload,
    isoformat,
    meta_payload,
    source_detail,
    source_list_item,
    summary_payload,
)

BIND_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_RELOAD_BODY = 1024
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
UI_ROOT = PROJECT_ROOT / "ui"
STATIC_MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".webmanifest": "application/manifest+json",
}
UI_CSP = (
    "default-src 'self'; "
    "base-uri 'none'; "
    "form-action 'none'; "
    "frame-ancestors 'none'; "
    "object-src 'none'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self'; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "manifest-src 'self'"
)


class ApiError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        *,
        details: dict | None = None,
        allow: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details
        self.allow = allow
        self.headers = headers or {}


class ApiHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "AgroEcoCurator"
    sys_version = ""

    # Silencia logs de acesso e evita stack traces no terminal.
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def version_string(self) -> str:
        return self.server_version

    def do_GET(self) -> None:  # noqa: N802
        self._dispatch("GET")

    def do_HEAD(self) -> None:  # noqa: N802
        self._dispatch("HEAD")

    def do_POST(self) -> None:  # noqa: N802
        self._dispatch("POST")

    def do_PUT(self) -> None:  # noqa: N802
        self._dispatch("PUT")

    def do_DELETE(self) -> None:  # noqa: N802
        self._dispatch("DELETE")

    def do_PATCH(self) -> None:  # noqa: N802
        self._dispatch("PATCH")

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._dispatch("OPTIONS")

    @property
    def provider(self) -> SnapshotProvider:
        return self.server.provider  # type: ignore[attr-defined]

    def _dispatch(self, method: str) -> None:
        self._request_handle = self.provider.get()
        try:
            self._check_host()
            self._check_origin()
            parsed = urlsplit(self.path)
            route, value, allow = self._route(parsed.path)
            effective_method = "GET" if method == "HEAD" and "GET" in allow else method
            if effective_method not in allow:
                raise ApiError(
                    405,
                    "method_not_allowed",
                    f"Método {method} não permitido para esta rota.",
                    allow=", ".join(sorted(allow)),
                )

            if route == "reload":
                self._handle_reload(parsed)
                return

            if route == "static":
                self._respond_static(value)
                return

            if route in {"health", "meta", "summary", "integrity", "example_detail", "source_detail", "reload_token"}:
                if parsed.query:
                    raise ApiError(
                        400,
                        "unexpected_query",
                        "Esta rota não aceita parâmetros de consulta.",
                    )

            if route == "health":
                self._respond_health()
            elif route == "meta":
                self._respond_meta()
            elif route == "summary":
                self._respond_summary()
            elif route == "integrity":
                self._respond_integrity()
            elif route == "reload_token":
                self._respond_reload_token()
            elif route == "examples":
                self._respond_examples(parsed.query)
            elif route == "example_detail":
                self._respond_example_detail(value)
            elif route == "sources":
                self._respond_sources(parsed.query)
            elif route == "source_detail":
                self._respond_source_detail(value)
            else:  # pragma: no cover - rota sempre conhecida
                raise ApiError(404, "not_found", "Rota não encontrada.")
        except QueryError as exc:
            self._send_error(
                ApiError(400, exc.code, exc.message, details=exc.details),
                self._request_handle,
            )
        except ApiError as exc:
            self._send_error(exc, self._request_handle)
        except Exception:  # noqa: BLE001 - resposta genérica, sem stack trace
            self._send_error(
                ApiError(500, "internal_error", "Erro interno inesperado."),
                self._request_handle,
            )

    def _route(self, path: str) -> tuple[str, str, set[str]]:
        if path == "/api/health":
            return "health", "", {"GET", "HEAD"}
        if path == "/api/meta":
            return "meta", "", {"GET", "HEAD"}
        if path == "/api/summary":
            return "summary", "", {"GET", "HEAD"}
        if path == "/api/integrity":
            return "integrity", "", {"GET", "HEAD"}
        if path == "/api/examples":
            return "examples", "", {"GET", "HEAD"}
        if path.startswith("/api/examples/"):
            identifier = unquote(path[len("/api/examples/") :])
            if not identifier or "/" in identifier:
                raise ApiError(404, "not_found", "Exemplo não encontrado.")
            self._validate_identifier(identifier)
            return "example_detail", identifier, {"GET", "HEAD"}
        if path == "/api/sources":
            return "sources", "", {"GET", "HEAD"}
        if path.startswith("/api/sources/"):
            identifier = unquote(path[len("/api/sources/") :])
            if not identifier or "/" in identifier:
                raise ApiError(404, "not_found", "Fonte não encontrada.")
            self._validate_identifier(identifier)
            return "source_detail", identifier, {"GET", "HEAD"}
        if path == "/api/reload-token":
            return "reload_token", "", {"GET", "HEAD"}
        if path == "/api/reload" or path.startswith("/api/reload/"):
            return "reload", "", {"POST"}
        if path == "/":
            return "static", "index.html", {"GET", "HEAD"}
        if path == "/exemplos" or path == "/exemplos/":
            return "static", "index.html", {"GET", "HEAD"}
        if path.startswith("/exemplos/"):
            identifier = unquote(path[len("/exemplos/") :])
            if identifier.endswith("/"):
                identifier = identifier[:-1]
            if not identifier or "/" in identifier:
                raise ApiError(404, "not_found", "Exemplo não encontrado.")
            self._validate_identifier(identifier)
            return "static", "index.html", {"GET", "HEAD"}
        if path == "/fontes" or path == "/fontes/":
            return "static", "index.html", {"GET", "HEAD"}
        if path.startswith("/fontes/"):
            identifier = unquote(path[len("/fontes/") :])
            if identifier.endswith("/"):
                identifier = identifier[:-1]
            if not identifier or "/" in identifier:
                raise ApiError(404, "not_found", "Fonte não encontrada.")
            self._validate_identifier(identifier)
            return "static", "index.html", {"GET", "HEAD"}
        if path == "/integridade" or path == "/integridade/":
            return "static", "index.html", {"GET", "HEAD"}
        if path.startswith("/ui/"):
            return "static", path[len("/ui/") :], {"GET", "HEAD"}
        raise ApiError(404, "not_found", "Rota não encontrada.")

    def _validate_identifier(self, identifier: str) -> None:
        if ".." in identifier or not ID_RE.fullmatch(identifier):
            raise ApiError(
                400,
                "invalid_identifier",
                "Identificador inválido.",
                details={"value": identifier[:64]},
            )

    def _server_port(self) -> int:
        return int(self.server.server_address[1])  # type: ignore[attr-defined]

    def _check_host(self) -> None:
        values = self.headers.get_all("Host") or []
        if len(values) != 1:
            raise ApiError(400, "invalid_host", "Cabeçalho Host ausente ou duplicado.")
        host = values[0].strip()
        if not host or host.startswith("["):
            raise ApiError(400, "invalid_host", "Cabeçalho Host inválido.")
        if ":" in host:
            hostname, port_text = host.rsplit(":", 1)
            if not port_text.isdigit() or int(port_text) != self._server_port():
                raise ApiError(400, "invalid_host", "Cabeçalho Host inválido.")
        else:
            hostname = host
        if hostname.casefold() not in {"127.0.0.1", "localhost"}:
            raise ApiError(400, "invalid_host", "Host não permitido.")

    def _check_origin(self) -> None:
        origins = self.headers.get_all("Origin") or []
        if origins:
            if len(origins) != 1:
                raise ApiError(403, "invalid_origin", "Origem inválida.")
            origin = origins[0].strip().lower()
            port = self._server_port()
            allowed = {
                f"http://127.0.0.1:{port}",
                f"http://localhost:{port}",
            }
            if origin not in allowed:
                raise ApiError(403, "invalid_origin", "Origem não permitida.")

        sites = self.headers.get_all("Sec-Fetch-Site") or []
        if sites:
            if len(sites) != 1:
                raise ApiError(403, "invalid_fetch_site", "Requisição inválida.")
            site = sites[0].strip().lower()
            if site not in {"same-origin", "none"}:
                raise ApiError(
                    403,
                    "invalid_fetch_site",
                    "Requisição entre origens não permitida.",
                )

    def _check_reload_csrf(self) -> None:
        values = self.headers.get_all("X-AgroEco-Reload") or []
        if len(values) != 1:
            raise ApiError(
                403,
                "missing_reload_token",
                "Cabeçalho X-AgroEco-Reload ausente ou duplicado.",
            )
        token = values[0].strip()
        if not token or not hmac.compare_digest(token, self.provider.csrf_token):
            raise ApiError(403, "invalid_reload_token", "Token de recarga inválido.")

    def _check_reload_request(self, parsed) -> None:
        if parsed.path != "/api/reload":
            raise ApiError(
                400,
                "reload_path_not_allowed",
                "A rota de recarga não aceita caminhos adicionais.",
            )
        if parsed.query:
            raise ApiError(
                400,
                "reload_query_not_allowed",
                "A rota de recarga não aceita parâmetros.",
            )
        self._check_reload_csrf()

        if self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            raise ApiError(400, "reload_body_not_allowed", "Corpo não permitido.")

        length_header = self.headers.get("Content-Length")
        if length_header is None:
            length = 0
        else:
            try:
                length = int(length_header, 10)
            except ValueError as exc:
                self.close_connection = True
                raise ApiError(400, "invalid_content_length", "Content-Length inválido.") from exc
            if length < 0:
                self.close_connection = True
                raise ApiError(400, "invalid_content_length", "Content-Length inválido.")

        if length > MAX_RELOAD_BODY:
            self.close_connection = True
            raise ApiError(
                413,
                "reload_body_too_large",
                f"Corpo excede o limite de {MAX_RELOAD_BODY} bytes.",
            )
        if length > 0:
            self.rfile.read(length)
            raise ApiError(
                400,
                "reload_body_not_allowed",
                "A rota de recarga não aceita corpo.",
            )

    def _handle_reload(self, parsed) -> None:
        self._check_reload_request(parsed)
        previous = self._request_handle
        try:
            handle = self.provider.reload()
        except ReloadBusy as exc:
            raise ApiError(
                409,
                "reload_busy",
                "Já existe uma recarga em andamento.",
                details={"snapshot_id": previous.snapshot_id},
            ) from exc
        except ReloadCooldown as exc:
            retry_after = max(1, math.ceil(exc.remaining))
            raise ApiError(
                429,
                "reload_cooldown",
                "Cooldown de recarga ativo.",
                details={"retry_after_seconds": round(exc.remaining, 3)},
                headers={"Retry-After": str(retry_after)},
            ) from exc
        except ReloadValidationFailed as exc:
            raise ApiError(
                422,
                exc.payload["code"],
                exc.payload["message"],
                details=exc.payload.get("details"),
            ) from exc
        except ReloadUnexpected as exc:
            raise ApiError(
                500,
                exc.payload["code"],
                exc.payload["message"],
                details=exc.payload.get("details"),
            ) from exc

        state = self.provider.status()
        view = replace(
            state,
            snapshot_id=handle.snapshot_id,
            loaded_at=handle.snapshot.loaded_at,
        )
        data = {
            "snapshot_id": handle.snapshot_id,
            "previous_snapshot_id": previous.snapshot_id,
            "loaded_at": isoformat(handle.snapshot.loaded_at),
            "reload_status": view.status,
        }
        self._send_json(
            200,
            envelope(
                data,
                handle.snapshot,
                view,
                extra_meta={"reload": self._reload_meta(view)},
            ),
        )

    def _respond_health(self) -> None:
        handle = self._request_handle
        view = self._view(handle)
        self._send_json(
            200,
            envelope(health_payload(handle.snapshot, view), handle.snapshot, view),
        )

    def _respond_meta(self) -> None:
        handle = self._request_handle
        view = self._view(handle)
        self._send_json(
            200,
            envelope(meta_payload(handle.snapshot, view), handle.snapshot, view),
        )

    def _respond_summary(self) -> None:
        handle = self._request_handle
        view = self._view(handle)
        self._send_json(
            200,
            envelope(summary_payload(handle.snapshot), handle.snapshot, view),
        )

    def _respond_integrity(self) -> None:
        handle = self._request_handle
        view = self._view(handle)
        self._send_json(
            200,
            envelope(integrity_payload(handle.snapshot), handle.snapshot, view),
        )

    def _respond_reload_token(self) -> None:
        handle = self._request_handle
        view = self._view(handle)
        data = {
            "header": "X-AgroEco-Reload",
            "token": self.provider.csrf_token,
            "scope": "process",
        }
        self._send_json(200, envelope(data, handle.snapshot, view))

    def _respond_examples(self, query: str) -> None:
        handle = self._request_handle
        view = self._view(handle)
        params = parse_params(query, EXAMPLE_PARAMS)
        limit, offset = parse_pagination(params)
        sort, reverse = parse_sort(params, EXAMPLE_SORT_FIELDS, "example_id")
        ids = filter_examples(handle.snapshot, params)
        ids = sort_examples(handle.snapshot, ids, sort, reverse)
        total = len(ids)
        page = ids[offset : offset + limit]
        data = {
            "items": [example_list_item(handle.snapshot, example_id) for example_id in page],
            "total": total,
            "limit": limit,
            "offset": offset,
        }
        extra_meta = {
            "pagination": {
                "total": total,
                "limit": limit,
                "offset": offset,
                "returned": len(page),
            },
            "sort": sort,
            "order": "desc" if reverse else "asc",
        }
        self._send_json(
            200,
            envelope(data, handle.snapshot, view, extra_meta=extra_meta),
        )

    def _respond_example_detail(self, example_id: str) -> None:
        handle = self._request_handle
        if example_id not in handle.snapshot.examples or example_id not in handle.snapshot.audits:
            raise ApiError(404, "example_not_found", "Exemplo não encontrado.")
        view = self._view(handle)
        self._send_json(
            200,
            envelope(
                example_detail(handle.snapshot, example_id),
                handle.snapshot,
                view,
            ),
        )

    def _respond_sources(self, query: str) -> None:
        handle = self._request_handle
        view = self._view(handle)
        params = parse_params(query, SOURCE_PARAMS)
        limit, offset = parse_pagination(params)
        sort, reverse = parse_sort(params, SOURCE_SORT_FIELDS, "source_id")
        usage = build_source_usage(handle.snapshot)
        ids = filter_sources(handle.snapshot, params, usage)
        ids = sort_sources(handle.snapshot, ids, sort, reverse, usage)
        total = len(ids)
        page = ids[offset : offset + limit]
        data = {
            "items": [
                source_list_item(handle.snapshot, source_id, usage) for source_id in page
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
        }
        extra_meta = {
            "pagination": {
                "total": total,
                "limit": limit,
                "offset": offset,
                "returned": len(page),
            },
            "sort": sort,
            "order": "desc" if reverse else "asc",
        }
        self._send_json(
            200,
            envelope(data, handle.snapshot, view, extra_meta=extra_meta),
        )

    def _respond_source_detail(self, source_id: str) -> None:
        handle = self._request_handle
        if source_id not in handle.snapshot.catalog:
            raise ApiError(404, "source_not_found", "Fonte não encontrada.")
        usage = build_source_usage(handle.snapshot)
        view = self._view(handle)
        self._send_json(
            200,
            envelope(
                source_detail(handle.snapshot, source_id, usage),
                handle.snapshot,
                view,
            ),
        )

    def _view(self, handle: SnapshotHandle) -> ReloadState:
        state = self.provider.status()
        return replace(
            state,
            snapshot_id=handle.snapshot_id,
            loaded_at=handle.snapshot.loaded_at,
        )

    def _reload_meta(self, view: ReloadState) -> dict[str, Any]:
        return {
            "status": view.status,
            "last_reload_at": isoformat(view.last_reload_at),
            "last_error": view.last_error,
            "cooldown_remaining": round(view.cooldown_remaining, 3),
        }

    def _static_target(self, relative: str) -> Path:
        """Resolve um recurso estático confinado ao diretório ``ui/``."""
        ui_root: Path = self.server.ui_root  # type: ignore[attr-defined]
        if not relative:
            raise ApiError(404, "not_found", "Recurso não encontrado.")
        if "\x00" in relative or "\\" in relative:
            raise ApiError(404, "not_found", "Recurso não encontrado.")

        decoded = unquote(relative)
        if (
            not decoded
            or "\x00" in decoded
            or "\\" in decoded
            or decoded.startswith("/")
        ):
            raise ApiError(404, "not_found", "Recurso não encontrado.")

        segments = decoded.split("/")
        if any(segment in {"", ".", ".."} for segment in segments):
            raise ApiError(404, "not_found", "Recurso não encontrado.")

        suffix = Path(decoded).suffix.lower()
        if suffix not in STATIC_MIME:
            raise ApiError(404, "not_found", "Recurso não encontrado.")

        candidate = ui_root / decoded
        try:
            resolved = candidate.resolve(strict=True)
            root = ui_root.resolve(strict=True)
        except (OSError, RuntimeError):
            raise ApiError(404, "not_found", "Recurso não encontrado.") from None

        try:
            resolved.relative_to(root)
        except ValueError:
            raise ApiError(404, "not_found", "Recurso não encontrado.") from None

        if not resolved.is_file():
            raise ApiError(404, "not_found", "Recurso não encontrado.")
        return resolved

    def _respond_static(self, relative: str) -> None:
        target = self._static_target(relative)
        try:
            body = target.read_bytes()
        except OSError:
            raise ApiError(404, "not_found", "Recurso não encontrado.") from None

        content_type = STATIC_MIME[target.suffix.lower()]
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Pragma", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", UI_CSP)
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_error(self, error: ApiError, handle: SnapshotHandle) -> None:
        view = self._view(handle)
        payload = envelope(
            None,
            handle.snapshot,
            view,
            extra_meta={"reload": self._reload_meta(view)},
            error={
                "code": error.code,
                "message": error.message,
                "details": error.details,
            },
        )
        self._send_json(
            error.status,
            payload,
            allow=error.allow,
            extra_headers=error.headers,
        )

    def _send_json(
        self,
        status: int,
        payload: dict[str, Any],
        *,
        allow: str | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        body = json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Pragma", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if allow:
            self.send_header("Allow", allow)
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)


class ApiServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        address: tuple[str, int],
        provider: SnapshotProvider,
        config: Config,
        *,
        ui_root: Path | None = None,
    ) -> None:
        super().__init__(address, ApiHandler)
        self.provider = provider
        self.config = config
        self.ui_root = (ui_root or UI_ROOT).resolve()

    def handle_error(self, request, client_address) -> None:  # noqa: ANN001
        # Nunca imprime stack trace; a resposta HTTP já é tratada pelo handler.
        return


def create_server(
    config: Config,
    provider: SnapshotProvider,
    *,
    port: int = DEFAULT_PORT,
    ui_root: Path | None = None,
) -> ApiServer:
    if not 0 <= port <= 65535:
        raise ValueError("Porta inválida.")
    return ApiServer((BIND_HOST, port), provider, config, ui_root=ui_root)


def _port(value: str) -> int:
    try:
        port = int(value, 10)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("A porta deve ser um inteiro.") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("A porta deve estar entre 1 e 65535.")
    return port


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agroeco-curator-api",
        description=(
            "API HTTP local somente leitura do AgroEco Curator. "
            "Escuta exclusivamente em 127.0.0.1."
        ),
    )
    parser.add_argument(
        "--dataset-root",
        help="Caminho da Base de Datasets. Precede a variável de ambiente e o arquivo local.",
    )
    parser.add_argument(
        "--config",
        help="Arquivo JSON de configuração. Padrão: config.local.json, se existir.",
    )
    parser.add_argument(
        "--port",
        type=_port,
        default=DEFAULT_PORT,
        help=f"Porta local (padrão: {DEFAULT_PORT}). O endereço de bind é sempre 127.0.0.1.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"AgroEco Curator API {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        config = load_config(args.dataset_root, args.config)
    except ConfigError as exc:
        print(f"Erro de configuração: {exc}", file=sys.stderr)
        return 2

    try:
        snapshot = load_snapshot(config)
    except SnapshotBuildError as exc:
        print(render_failure(exc), file=sys.stderr)
        return 2

    provider = SnapshotProvider(config, snapshot)
    try:
        server = create_server(config, provider, port=args.port)
    except OSError as exc:
        print(f"Não foi possível abrir 127.0.0.1:{args.port}: {exc}", file=sys.stderr)
        return 1
    port = server.server_address[1]
    print("AgroEco Curator")
    print(f"Bind: {BIND_HOST}:{port} (somente local)")
    print(f"Base: {config.dataset_root.name}")
    print(f"Snapshot: {provider.get().snapshot_id} · regras v{snapshot.rules_version}")
    print(f"Interface: http://{BIND_HOST}:{port}/")
    print(f"Health: http://{BIND_HOST}:{port}/api/health")
    print("Encerre com Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando...")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
