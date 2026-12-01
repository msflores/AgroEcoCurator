"""Resolução do caminho da Base de Datasets."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_CONFIG_NAME = "config.local.json"
DEFAULT_LOCAL_CONFIG = PROJECT_ROOT / LOCAL_CONFIG_NAME
ENV_VAR = "AGROECO_DATASET_ROOT"


class ConfigError(Exception):
    """Configuração inválida ou insuficiente."""


@dataclass(frozen=True)
class Config:
    dataset_root: Path
    config_path: Path | None = None


def _resolve_from(base: Path, value: str) -> Path:
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate.resolve()


def _read_config_file(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"Não foi possível ler {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path}: JSON inválido: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise ConfigError(f"{path}: o conteúdo deve ser um objeto JSON.")
    return value


def load_config(
    dataset_root_arg: str | None = None,
    config_arg: str | None = None,
    *,
    env: Mapping[str, str] | None = None,
    cwd: Path | None = None,
) -> Config:
    """Resolve a configuração na ordem CLI > ambiente > arquivo local.

    O caminho relativo do CLI/ambiente é resolvido a partir do diretório atual.
    O caminho relativo dentro do arquivo de configuração é resolvido a partir
    do diretório desse arquivo.
    """
    env = os.environ if env is None else env
    cwd = Path.cwd() if cwd is None else cwd

    config_path: Path | None
    if config_arg:
        candidate = Path(config_arg).expanduser()
        if not candidate.is_absolute():
            candidate = cwd / candidate
        config_path = candidate.resolve()
        if not config_path.is_file():
            raise ConfigError(f"Arquivo de configuração não encontrado: {config_path}")
    elif DEFAULT_LOCAL_CONFIG.is_file():
        config_path = DEFAULT_LOCAL_CONFIG.resolve()
    else:
        config_path = None

    config_data: dict = {}
    if config_path is not None:
        config_data = _read_config_file(config_path)

    if dataset_root_arg:
        dataset_root = _resolve_from(cwd, dataset_root_arg)
        source = "argumento --dataset-root"
    elif env.get(ENV_VAR, "").strip():
        dataset_root = _resolve_from(cwd, env[ENV_VAR].strip())
        source = f"variável {ENV_VAR}"
    elif isinstance(config_data.get("dataset_root"), str) and config_data["dataset_root"].strip():
        base = config_path.parent if config_path is not None else cwd
        dataset_root = _resolve_from(base, config_data["dataset_root"].strip())
        source = f"arquivo {config_path}"
    else:
        raise ConfigError(
            "Caminho da Base de Datasets não configurado. "
            f"Use --dataset-root, a variável {ENV_VAR} ou {LOCAL_CONFIG_NAME}. "
            "Veja config.example.json."
        )

    if not dataset_root.exists():
        raise ConfigError(f"Caminho da Base não existe ({source}): {dataset_root}")
    if not dataset_root.is_dir():
        raise ConfigError(f"Caminho da Base não é um diretório ({source}): {dataset_root}")

    return Config(dataset_root=dataset_root, config_path=config_path)
