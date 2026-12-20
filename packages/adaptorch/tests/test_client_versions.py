"""Exercise the public commands and guard against partial release bumps."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PACKAGES = ROOT / "packages"
CLIENTS = ("adaptorch-client", "adaptorch-cli", "adaptorch-mcp")
SOURCE = os.pathsep.join(str(PACKAGES / name / "src") for name in CLIENTS)
SDK = tomllib.loads((PACKAGES / "adaptorch-client/pyproject.toml").read_text())["project"]
VERSION = SDK["version"]


class ClientVersionTests(unittest.TestCase):
    def run_client(self, *args: str, stdin: str = "") -> str:
        result = subprocess.run(
            [sys.executable, *args],
            env={"PYTHONPATH": SOURCE, "PYTHONUTF8": "1"},
            input=stdin,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=15,
            check=True,
        )
        return result.stdout.strip()

    def test_versions_without_api_keys(self) -> None:
        self.assertEqual(
            self.run_client("-m", "adaptorch_cli", "--version"), f"adaptorchctl {VERSION}"
        )
        self.assertEqual(
            self.run_client("-m", "adaptorch_mcp", "--version"), f"adaptorch-mcp {VERSION}"
        )
        self.assertEqual(
            self.run_client("-c", "import adaptorch_client as sdk; print(sdk.__version__)"),
            VERSION,
        )

    def test_stdio_initialize_reports_the_same_version(self) -> None:
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "version-test", "version": "1"},
            },
        }
        output = self.run_client("-m", "adaptorch_mcp", stdin=json.dumps(request) + "\n")
        self.assertEqual(json.loads(output)["result"]["serverInfo"]["version"], VERSION)

    def test_public_gate_rejects_partial_bumps_before_build(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "scripts").mkdir()
            gate = root / "scripts/check_public_wheels.py"
            shutil.copy(ROOT / "scripts" / gate.name, gate)
            shutil.copy(ROOT / "uv.lock", root)
            for name in (*CLIENTS, "adaptorch"):
                manifest = root / "packages" / name / "pyproject.toml"
                manifest.parent.mkdir(parents=True)
                shutil.copy(PACKAGES / name / manifest.name, manifest)
                if name in CLIENTS:
                    source = manifest.parent / "src" / name.replace("-", "_") / "__init__.py"
                    source.parent.mkdir(parents=True)
                    shutil.copy(ROOT / source.relative_to(root), source)
            for path in (
                "packages/adaptorch-cli/pyproject.toml",
                "packages/adaptorch-mcp/src/adaptorch_mcp/__init__.py",
                "packages/adaptorch/pyproject.toml",
                "uv.lock",
            ):
                with self.subTest(path=path):
                    target = root / path
                    original = target.read_text()
                    target.write_text(original.replace(VERSION, "99.0.0", 1))
                    result = subprocess.run(
                        [sys.executable, str(gate), "--package", "adaptorch-client"],
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("must match" if path != "uv.lock" else "uv.lock", result.stderr)
                    target.write_text(original)
