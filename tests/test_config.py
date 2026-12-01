from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from curator.config import ConfigError, load_config


class ConfigTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.base = self.root / "base"
        self.base.mkdir()
        self.other = self.root / "other"
        self.other.mkdir()

    def test_cli_tem_precedencia(self) -> None:
        config = self.root / "config.json"
        config.write_text(json.dumps({"dataset_root": "outro"}), encoding="utf-8")
        result = load_config(
            str(self.base),
            str(config),
            env={"AGROECO_DATASET_ROOT": str(self.other)},
            cwd=self.root,
        )
        self.assertEqual(result.dataset_root, self.base.resolve())

    def test_variavel_de_ambiente(self) -> None:
        result = load_config(
            None,
            None,
            env={"AGROECO_DATASET_ROOT": str(self.other)},
            cwd=self.root,
        )
        self.assertEqual(result.dataset_root, self.other.resolve())

    def test_config_relativa_ao_arquivo(self) -> None:
        project = self.root / "projeto"
        project.mkdir()
        config = project / "config.local.json"
        config.write_text(json.dumps({"dataset_root": "../base"}), encoding="utf-8")
        result = load_config(None, str(config), env={}, cwd=self.root)
        self.assertEqual(result.dataset_root, self.base.resolve())

    def test_sem_configuracao(self) -> None:
        with self.assertRaises(ConfigError):
            load_config(None, None, env={}, cwd=self.root)

    def test_caminho_inexistente(self) -> None:
        with self.assertRaises(ConfigError):
            load_config(str(self.root / "nao-existe"), None, env={}, cwd=self.root)


if __name__ == "__main__":
    unittest.main()
