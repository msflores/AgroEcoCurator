"""Interface de linha de comando da Fase 1."""

from __future__ import annotations

import argparse
import sys
import traceback

from curator import __version__
from curator.config import ConfigError, load_config
from curator.issues import SnapshotBuildError
from curator.loader import load_snapshot
from curator.report import render_failure, render_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agroeco-curator",
        description=(
            "Diagnóstico somente leitura da Base de Datasets Agroecológicos. "
            "Não escreve na Base."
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
        "--version",
        action="version",
        version=f"AgroEco Curator {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = load_config(args.dataset_root, args.config)
    except ConfigError as exc:
        print(f"Erro de configuração: {exc}", file=sys.stderr)
        return 2

    try:
        snapshot = load_snapshot(config)
    except SnapshotBuildError as exc:
        print(render_failure(exc))
        return 2
    except Exception:  # noqa: BLE001 - falha inesperada
        print("Erro inesperado ao carregar o snapshot.", file=sys.stderr)
        traceback.print_exc()
        return 1

    print(render_report(snapshot))
    return 0
