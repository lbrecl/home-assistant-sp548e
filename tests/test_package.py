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
        self.assertEqual(repo.name, "Lumio SP548E")
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertTrue(manifest["config_flow"])
        self.assertEqual(manifest["codeowners"], ["@lbrecl"])
        self.assertEqual(manifest["requirements"], [])
        self.assertEqual((COMPONENT / "strings.json").read_bytes(),
                         (COMPONENT / "translations/en.json").read_bytes())
        for lang in ("fr", "en"):
            config = json.loads((COMPONENT / f"translations/{lang}.json").read_text())["config"]
            self.assertEqual(set(config["step"]), {"user", "manual", "confirm"})

    def test_card_package(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertIn("?v=" + manifest["version"], (COMPONENT / "__init__.py").read_text())
        card = (COMPONENT / "card.js").read_text()
        self.assertTrue((COMPONENT / "brand/pop.png").is_file())
        self.assertIn("window.customCards", card)
        self.assertIn("getStubConfig", card)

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

    def test_local_discovery(self):
        from custom_components.avcx_sp548e.client import DISCOVERY, HEADER
        adapters = [
            {"enabled": False, "ipv4": [{"address": "10.1.1.1", "network_prefix": 24}]},
            {"enabled": True, "ipv4": [{"address": "10.0.0.1", "network_prefix": 23}]},
        ]
        packet = HEADER + bytes(3) + b"\x63\0" + bytes.fromhex("020000000001") + b"\0SP548E"
        peer = ("10.0.1.7", 6454)
        with patch("socket.socket") as factory:
            sock = factory.return_value.__enter__.return_value
            sock.recvfrom.side_effect = [
                (packet, ("10.1.1.2", 6454)), (packet, ("10.0.1.6", 42)),
                (packet[:-1], peer), (packet, peer), (packet, peer),
                (packet.replace(b"\x01\0SP", b"\x02\0SP"), ("10.0.1.8", 6454)),
                TimeoutError(),
            ]
            self.assertEqual(Client.discover(adapters), {
                "02:00:00:00:00:01": "10.0.1.7", "02:00:00:00:00:02": "10.0.1.8"})
            sock.sendto.assert_called_once_with(DISCOVERY, ("10.0.1.255", 6454))

    def test_no_enabled_network(self):
        with patch("socket.socket") as factory:
            self.assertEqual(Client.discover([]), {})
            factory.assert_not_called()
