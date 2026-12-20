#!/usr/bin/env python3
"""Fail when a public wheel carries engine code or depends on the private core.

The private engine must not be published again; every distribution this repository
publishes must stay thin. Removing older PyPI artifacts is a separate owner action.
The rule is mechanical:

* a wheel may only contain the import package that belongs to it
  (``adaptorch-client`` -> ``adaptorch_client`` ...); the ``adaptorch``
  meta-package may contain no code at all;
* no wheel may declare a ``Requires-Dist`` on the ``adaptorch`` distribution
  (the core, or the meta-package itself);
* no shipped module may import the private ``adaptorch`` engine at module level.
  A guarded import inside a function (an optional parity probe) is allowed; a
  module-level one means the module cannot load without the engine.

Usage::

    python scripts/check_public_wheels.py --package adaptorch adaptorch-client adaptorch-cli
    python scripts/check_public_wheels.py --wheel dist/adaptorch-0.6.5-py3-none-any.whl \
        --distribution adaptorch

Exit ``0`` when every checked wheel passes, ``1`` on any FAIL, ``2`` when a
build or read fails. There is no package-name exemption: the in-process engine
bridge lives in ``packages/adaptorch-mcp/legacy`` and never ships.
"""

from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_DISTRIBUTIONS = frozenset({"adaptorch", "adaptorch-core"})
CORE_IMPORT_ROOTS = frozenset({"adaptorch", "adaptorch_core"})
ALLOWED_TOP_LEVEL: dict[str, frozenset[str]] = {
    "adaptorch": frozenset(),
    "adaptorch-client": frozenset({"adaptorch_client"}),
    "adaptorch-cli": frozenset({"adaptorch_cli"}),
    "adaptorch-mcp": frozenset({"adaptorch_mcp"}),
}
_REQUIREMENT_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


class GateError(Exception):
    """A wheel could not be built or read; the gate cannot give a verdict."""


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


@dataclass(frozen=True, slots=True)
class WheelFacts:
    distribution: str
    top_level: frozenset[str]
    requires: tuple[str, ...]
    engine_importers: tuple[str, ...] = ()


def module_level_engine_import(source: bytes) -> bool:
    """Return whether a module imports the private engine at module level."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Import):
            roots = {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots = {node.module.split(".")[0]}
        else:
            continue
        if roots & CORE_IMPORT_ROOTS:
            return True
    return False


def inspect_wheel(path: Path) -> WheelFacts:
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise GateError(f"cannot read wheel {path}: {exc}") from exc
    with archive:
        names = archive.namelist()
        metadata_names = [
            n for n in names if n.endswith(".dist-info/METADATA") and n.count("/") == 1
        ]
        if len(metadata_names) != 1:
            raise GateError(f"{path.name} has {len(metadata_names)} METADATA files, expected 1")
        metadata = archive.read(metadata_names[0]).decode("utf-8")
        try:
            engine_importers = tuple(
                sorted(
                    n
                    for n in names
                    if n.endswith(".py") and module_level_engine_import(archive.read(n))
                )
            )
        except SyntaxError as exc:
            raise GateError(f"{path.name} ships an unparseable module: {exc}") from exc
    top_level = frozenset(
        n.split("/", 1)[0] for n in names if not n.split("/", 1)[0].endswith(".dist-info")
    )
    distribution = ""
    requires: list[str] = []
    for line in metadata.splitlines():
        if line.startswith("Name: "):
            distribution = normalize(line.removeprefix("Name: ").strip())
        elif line.startswith("Requires-Dist: "):
            requires.append(line.removeprefix("Requires-Dist: ").strip())
    return WheelFacts(distribution, top_level, tuple(requires), engine_importers)


def evaluate(facts: WheelFacts, distribution: str) -> tuple[list[str], list[str]]:
    """Return (failures, warnings) for one wheel."""
    failures: list[str] = []
    warnings: list[str] = []
    if facts.distribution != normalize(distribution):
        failures.append(f"wheel Name is {facts.distribution!r}, expected {distribution!r}")
    allowed = ALLOWED_TOP_LEVEL.get(normalize(distribution))
    if allowed is None:
        failures.append(f"{distribution!r} is not a known public distribution")
        allowed = frozenset()
    for module in sorted(facts.top_level - allowed):
        failures.append(f"top-level module {module!r} must not ship in {distribution}")
    for module in facts.engine_importers:
        failures.append(f"{module} imports the private engine at module level")
    for requirement in facts.requires:
        match = _REQUIREMENT_NAME.match(requirement)
        if match is None:
            failures.append(f"unparseable Requires-Dist {requirement!r}")
            continue
        dependency = normalize(match.group(1))
        if dependency in CORE_DISTRIBUTIONS:
            failures.append(f"depends on the core distribution {dependency!r}: {requirement}")
    return failures, warnings


def check_client_versions(root: Path) -> None:
    """Require one version across the public source set before any package upload."""
    packages = root / "packages"
    lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    locked = {
        entry["name"]: entry["version"]
        for entry in lock["package"]
        if "editable" in entry["source"]
    }
    sdk = packages / "adaptorch-client" / "pyproject.toml"
    version = tomllib.loads(sdk.read_text(encoding="utf-8"))["project"]["version"]
    pins = [f"adaptorch-client=={version}"]
    expected = {
        "adaptorch-client": [],
        "adaptorch-cli": pins,
        "adaptorch-mcp": pins,
        "adaptorch": [*pins, f"adaptorch-cli=={version}"],
    }
    for name, dependencies in expected.items():
        project_file = packages / name / "pyproject.toml"
        project = tomllib.loads(project_file.read_text(encoding="utf-8"))["project"]
        if project["name"] != name or project["version"] != version:
            raise GateError(f"{name} must match adaptorch-client {version}")
        if sorted(project["dependencies"]) != sorted(dependencies):
            raise GateError(f"{name} must require {dependencies}")
        if name == "adaptorch":  # Code-free meta-package outside the uv workspace.
            continue
        if locked.get(name) != version:
            raise GateError(f"uv.lock does not match {name} {version}")
        source = packages / name / "src" / name.replace("-", "_") / "__init__.py"
        versions = [
            node.value.value
            for node in ast.parse(source.read_bytes()).body
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
            and any(isinstance(t, ast.Name) and t.id == "__version__" for t in node.targets)
        ]
        if versions != [version]:
            raise GateError(f"{name}.__version__ must match {version}")


def build_wheel(package: str, outdir: Path) -> Path:
    package_dir = REPO_ROOT / "packages" / package
    outdir = outdir / package  # one directory per package: wheel names share prefixes
    result = subprocess.run(
        [sys.executable, "-m", "build", "--wheel", "--outdir", str(outdir), str(package_dir)],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise GateError(f"build failed for {package}:\n{result.stderr.strip()[-2000:]}")
    wheels = sorted(outdir.glob("*.whl"))
    if len(wheels) != 1:
        raise GateError(f"expected one wheel for {package}, found {wheels}")
    return wheels[0]


def report(distribution: str, wheel: Path) -> bool:
    failures, warnings = evaluate(inspect_wheel(wheel), distribution)
    for warning in warnings:
        print(f"WARN  {distribution}: {warning}")
    for failure in failures:
        print(f"FAIL  {distribution}: {failure}")
    if not failures:
        print(f"PASS  {distribution}: {wheel.name}")
    return not failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Public wheel gate for the AdaptOrch packages.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--package", nargs="+", help="package directory names under packages/")
    group.add_argument("--wheel", type=Path, help="inspect an already-built wheel")
    parser.add_argument("--distribution", help="distribution name for --wheel")
    args = parser.parse_args(argv)

    ok = True
    try:
        if args.wheel is not None:
            if not args.distribution:
                parser.error("--wheel requires --distribution")
            ok = report(args.distribution, args.wheel)
        else:
            check_client_versions(REPO_ROOT)
            with tempfile.TemporaryDirectory() as tmp:
                for package in args.package:
                    ok = report(package, build_wheel(package, Path(tmp))) and ok
    except GateError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
