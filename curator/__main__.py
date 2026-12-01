"""Permite executar o diagnóstico com ``python3 -m curator``."""

import sys

sys.dont_write_bytecode = True

from curator.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
