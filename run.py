#!/usr/bin/env python3
"""Ponto de entrada do AgroEco Curator (Fase 1: diagnóstico CLI)."""

import sys

# Antes de importar qualquer módulo do projeto ou da Base de Datasets.
sys.dont_write_bytecode = True

from curator.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
