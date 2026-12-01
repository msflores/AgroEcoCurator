"""Provedor do snapshot em memória e recarga atômica.

A API lê sempre um ``SnapshotHandle`` imutável. A recarga monta um novo snapshot
fora do estado visível e só o publica depois de todas as verificações
bloqueantes passarem. Requisições que já capturaram um handle continuam usando
o snapshot antigo até o fim.
"""

from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from curator.config import Config
from curator.issues import Issue, SnapshotBuildError, sanitize_text
from curator.loader import load_snapshot
from curator.models import Snapshot

SnapshotLoader = Callable[[Config], Snapshot]

MAX_DETAIL_ITEMS = 100


@dataclass(frozen=True)
class SnapshotHandle:
    snapshot: Snapshot
    snapshot_id: int


@dataclass(frozen=True)
class ReloadState:
    status: str
    last_error: dict | None
    last_reload_at: datetime | None
    cooldown_remaining: float
    snapshot_id: int
    loaded_at: datetime


class ReloadError(Exception):
    """Base das falhas de recarga."""


class ReloadBusy(ReloadError):
    """Já existe uma recarga em andamento."""


class ReloadCooldown(ReloadError):
    """Cooldown entre recargas ainda está ativo."""

    def __init__(self, remaining: float) -> None:
        super().__init__("Cooldown de recarga ativo.")
        self.remaining = max(0.0, remaining)


class ReloadValidationFailed(ReloadError):
    """A validação global do novo snapshot falhou."""

    def __init__(self, payload: dict) -> None:
        super().__init__(payload.get("message", "Falha de validação global."))
        self.payload = payload


class ReloadUnexpected(ReloadError):
    """Erro inesperado durante a recarga."""

    def __init__(self, payload: dict) -> None:
        super().__init__(payload.get("message", "Erro inesperado na recarga."))
        self.payload = payload


def _issue_payload(issue: Issue, root) -> dict:
    return {
        "severity": issue.severity,
        "code": issue.code,
        "message": sanitize_text(issue.message, root),
        "example_id": issue.example_id,
        "dimension": issue.dimension,
        "path": sanitize_text(issue.path, root) if issue.path else None,
    }


def _issues_payload(issues: list[Issue], root, severity: str) -> tuple[list[dict], bool]:
    selected = [issue for issue in issues if issue.severity == severity]
    truncated = len(selected) > MAX_DETAIL_ITEMS
    return (
        [_issue_payload(issue, root) for issue in selected[:MAX_DETAIL_ITEMS]],
        truncated,
    )


def _validation_payload(error: SnapshotBuildError) -> dict:
    errors, errors_truncated = _issues_payload(error.issues, error.dataset_root, "error")
    warnings, warnings_truncated = _issues_payload(
        error.issues, error.dataset_root, "warning"
    )
    infos, infos_truncated = _issues_payload(error.issues, error.dataset_root, "info")
    return {
        "code": "reload_validation_failed",
        "message": (
            "A recarga falhou na validação global. "
            "O snapshot anterior foi mantido."
        ),
        "details": {
            "errors": errors,
            "warnings": warnings,
            "infos": infos,
            "truncated": errors_truncated or warnings_truncated or infos_truncated,
        },
    }


def _unexpected_payload(error: Exception, root) -> dict:
    message = sanitize_text(str(error), root)
    return {
        "code": "reload_unexpected",
        "message": "Erro inesperado durante a recarga. O snapshot anterior foi mantido.",
        "details": {"type": type(error).__name__, "message": message},
    }


class SnapshotProvider:
    """Mantém o snapshot atual e coordena recargas manuais."""

    def __init__(
        self,
        config: Config,
        initial_snapshot: Snapshot,
        *,
        loader: SnapshotLoader = load_snapshot,
        cooldown_seconds: float = 1.0,
        csrf_token: str | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._config = config
        self._loader = loader
        self._cooldown_seconds = max(0.0, float(cooldown_seconds))
        self._clock = clock
        self._csrf_token = csrf_token or secrets.token_urlsafe(32)

        self._handle = SnapshotHandle(snapshot=initial_snapshot, snapshot_id=1)
        self._reload_lock = threading.Lock()
        self._state_lock = threading.Lock()

        self._status = "ok"
        self._last_error: dict | None = None
        self._last_reload_at: datetime | None = None
        self._last_reload_monotonic: float | None = None

    @property
    def config(self) -> Config:
        return self._config

    @property
    def csrf_token(self) -> str:
        return self._csrf_token

    @property
    def cooldown_seconds(self) -> float:
        return self._cooldown_seconds

    def get(self) -> SnapshotHandle:
        """Retorna um handle imutável; a troca de snapshot é atômica."""
        return self._handle

    def status(self) -> ReloadState:
        with self._state_lock:
            remaining = 0.0
            if self._last_reload_monotonic is not None:
                elapsed = self._clock() - self._last_reload_monotonic
                remaining = max(0.0, self._cooldown_seconds - elapsed)
            handle = self._handle
            return ReloadState(
                status=self._status,
                last_error=self._last_error,
                last_reload_at=self._last_reload_at,
                cooldown_remaining=remaining,
                snapshot_id=handle.snapshot_id,
                loaded_at=handle.snapshot.loaded_at,
            )

    def reload(self) -> SnapshotHandle:
        """Executa uma recarga exclusiva e publica o novo snapshot atomicamente."""
        if not self._reload_lock.acquire(blocking=False):
            raise ReloadBusy()

        try:
            now = self._clock()
            with self._state_lock:
                if self._last_reload_monotonic is not None:
                    elapsed = now - self._last_reload_monotonic
                    if elapsed < self._cooldown_seconds:
                        raise ReloadCooldown(self._cooldown_seconds - elapsed)
                self._status = "running"
                self._last_error = None

            try:
                snapshot = self._loader(self._config)
            except SnapshotBuildError as exc:
                payload = _validation_payload(exc)
                with self._state_lock:
                    self._status = "failed"
                    self._last_error = payload
                    self._last_reload_monotonic = self._clock()
                    self._last_reload_at = datetime.now().astimezone()
                raise ReloadValidationFailed(payload) from exc
            except Exception as exc:  # noqa: BLE001 - resposta sanitizada
                payload = _unexpected_payload(exc, self._config.dataset_root)
                with self._state_lock:
                    self._status = "failed"
                    self._last_error = payload
                    self._last_reload_monotonic = self._clock()
                    self._last_reload_at = datetime.now().astimezone()
                raise ReloadUnexpected(payload) from exc

            with self._state_lock:
                previous = self._handle
                self._handle = SnapshotHandle(
                    snapshot=snapshot,
                    snapshot_id=previous.snapshot_id + 1,
                )
                self._status = "ok"
                self._last_error = None
                self._last_reload_monotonic = self._clock()
                self._last_reload_at = datetime.now().astimezone()
                return self._handle
        finally:
            self._reload_lock.release()
