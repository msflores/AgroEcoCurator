"""Importação controlada de ``schema_rules.py`` da Base de Datasets.

A importação é feita por caminho, sem copiar o módulo e sem inserir o diretório
``scripts/`` no ``sys.path``. O bytecode é desativado antes da execução para
não criar ``__pycache__`` dentro da Base.
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

from curator.contract import EXPECTED_DIMENSIONS, SUPPORTED_RULES_VERSION

REQUIRED_RULE_ATTRS = (
    "RULES_VERSION",
    "DIMENSIONS",
    "compute_effective",
    "content_sha256",
    "compute_eligibility",
    "eligible_for_1a",
    "expected_rights_status_from_sources",
    "CLEAR_RIGHTS_STATUS",
    "HUMAN_ACCEPTED_EFFECTIVE",
    "EXPERIMENTAL_ACCEPTED_EFFECTIVE",
    "AUTOMATED_STATUS",
    "HUMAN_STATUS",
    "EFFECTIVE_STATUS",
    "RIGHTS_STATUS",
    "EXAMPLE_STATUS",
    "PUBLICATION_DECISION",
    "RISK_RESOLUTION_STATUS",
)


class RulesError(Exception):
    """Falha ao importar ou homologar as regras oficiais."""


@dataclass(frozen=True)
class RulesModule:
    module: ModuleType
    version: str
    dimensions: tuple[str, ...]
    path: Path


def load_rules(dataset_root: Path) -> RulesModule:
    path = (dataset_root / "scripts" / "schema_rules.py").resolve()
    if not path.is_file():
        raise RulesError(f"Arquivo de regras não encontrado: {path}")

    # Garante que a importação não escreva __pycache__ na Base.
    sys.dont_write_bytecode = True

    spec = importlib.util.spec_from_file_location("agroeco_schema_rules", path)
    if spec is None or spec.loader is None:
        raise RulesError(f"Não foi possível preparar a importação de {path}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # noqa: BLE001 - a mensagem precisa ser diagnóstica
        raise RulesError(f"Falha ao importar {path}: {exc}") from exc

    missing = [name for name in REQUIRED_RULE_ATTRS if not hasattr(module, name)]
    if missing:
        raise RulesError(
            "schema_rules.py não expõe os atributos esperados: " + ", ".join(sorted(missing))
        )

    version = str(module.RULES_VERSION)
    dimensions = tuple(module.DIMENSIONS)
    if version != SUPPORTED_RULES_VERSION:
        raise RulesError(
            f"Versão de regras incompatível: {version!r}; "
            f"o Curator está homologado para {SUPPORTED_RULES_VERSION!r}."
        )
    if len(dimensions) != len(EXPECTED_DIMENSIONS) or set(dimensions) != set(EXPECTED_DIMENSIONS):
        raise RulesError(
            "Dimensões incompatíveis: "
            f"schema_rules.py define {dimensions!r}; esperado {EXPECTED_DIMENSIONS!r}."
        )

    return RulesModule(
        module=module,
        version=version,
        dimensions=dimensions,
        path=path,
    )
