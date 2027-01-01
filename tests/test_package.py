"""Offline Marketplace validation and device contract tests."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from homeassistant.components.marketplace.repositories.base import RepositoryManifest
from homeassistant.components.marketplace.repositories.integration import _check_loadable_manifest
from custom_components.avcx_sp548e.client import Client
from custom_components.avcx_sp548e.codec import plan

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "avcx_sp548e"


class PackageTests(unittest.TestCase):
    def test_marketplace(self):
        _check_loadable_manifest(COMPONENT, COMPONENT.name)
        repo = RepositoryManifest.from_dict(json.loads((ROOT / "hacs.json").read_text()))
        self.assertEqual(repo.homeassistant, "2026.11.0")
        self.assertFalse(repo.content_in_root)
        self.assertEqual(repo.name, "AVCX SP548E")
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertTrue(manifest["config_flow"])
        self.assertEqual(manifest["codeowners"], ["@lbrecl"])
        self.assertEqual(manifest["requirements"], [])
        self.assertEqual((COMPONENT / "strings.json").read_bytes(),
                         (COMPONENT / "translations/en.json").read_bytes())
        for lang in ("fr", "en"):
            config = json.loads((COMPONENT / f"translations/{lang}.json").read_text())["config"]
            self.assertEqual(set(config["step"]), {"user", "confirm"})

    def test_identity_change(self):
        client = Client("10.0.0.10", "02:00:00:00:00:01")
        with patch.object(Client, "discover_mac", return_value="02:00:00:00:00:02"):
            with self.assertRaises(ValueError):
                client.identify()

    def test_wrong_address(self):
        for addr in ("127.0.0.1", "203.0.113.1", "not-an-address"):
            with self.assertRaises(ValueError):
                Client.local_ip(addr)

    def test_power_guard(self):
        state = dict(mode=1, effect=1, brightness=120, power=False)
        with self.assertRaises(ValueError):
            plan(dict(cmd="power", value=1), state)
        self.assertEqual(plan(dict(cmd="power", value=0), state)[0][1], [0])
