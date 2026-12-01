#!/usr/bin/env python3
"""Ponto de entrada da API HTTP local (Fase 2)."""

import sys

# Antes de importar qualquer módulo do projeto ou da Base de Datasets.
sys.dont_write_bytecode = True

from curator.api import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
