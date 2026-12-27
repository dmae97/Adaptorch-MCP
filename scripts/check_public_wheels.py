#!/usr/bin/env python3
"""Fail when a public wheel or sdist carries forbidden files, leaks, or core dependencies.

The private engine must not be published again; every distribution this repository
publishes must stay thin. Removing older PyPI artifacts is a separate owner action.
The rule is mechanical and closed-world:

* a wheel may only contain the import package that belongs to it
  (``adaptorch-client`` -> ``adaptorch_client`` ...); the ``adaptorch``
  meta-package may contain no code at all;
* an sdist may only contain root packaging files, egg-info metadata, and
  ``src/<allowed_top_level>/`` for non-meta packages (excluding ``tests/`` and
  the in-process engine bridge in ``legacy/``);
* neither archive may ship symlinks, hardlinks, native binaries, bytecode,
  private-key files/headers, environment files, or local host paths;
* no archive may declare a ``Requires-Dist`` on the ``adaptorch`` distribution
  (the core, or the meta-package itself);
* no shipped module may import the private ``adaptorch`` engine at module level.
  A guarded import inside a function (an optional parity probe) is allowed; a
  module-level one means the module cannot load without the engine.

Usage::

    python scripts/check_public_wheels.py --package adaptorch adaptorch-client adaptorch-cli
    python scripts/check_public_wheels.py --wheel dist/adaptorch-0.6.6-py3-none-any.whl \
        --distribution adaptorch
    python scripts/check_public_wheels.py --sdist dist/adaptorch-0.6.6.tar.gz \
        --distribution adaptorch

Exit ``0`` when every checked artifact passes, ``1`` on any FAIL, ``2`` when a
build or read fails. There is no package-name exemption: the in-process engine
bridge lives in ``packages/adaptorch-mcp/legacy`` and never ships.
"""

from __future__ import annotations

import argparse
import ast
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

REPO_ROOT = Path(__file__).resolve().parents[1]
CORE_DISTRIBUTIONS = frozenset({"adaptorch", "adaptorch-core"})
CORE_IMPORT_ROOTS = frozenset({"adaptorch", "adaptorch_core"})
ALLOWED_TOP_LEVEL: dict[str, frozenset[str]] = {
    "adaptorch": frozenset(),
    "adaptorch-client": frozenset({"adaptorch_client"}),
    "adaptorch-cli": frozenset({"adaptorch_cli"}),
    "adaptorch-mcp": frozenset({"adaptorch_mcp"}),
}
ALLOWED_SDIST_ROOT_FILES = frozenset(
    {"LICENSE", "NOTICE", "PKG-INFO", "README.md", "pyproject.toml", "setup.cfg", "MANIFEST.in"}
)
FORBIDDEN_SUFFIXES = (
    ".so",
    ".pyd",
    ".pyc",
    ".pyo",
    ".wasm",
    ".rs",
    ".dll",
    ".dylib",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
)
FORBIDDEN_BASENAMES = frozenset({"auth.json", ".env"})
_REQUIREMENT_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
_LOCAL_PATH_PATTERN = re.compile(
    r"(/home/[A-Za-z0-9_.-]+|/mnt/[A-Za-z]/Users/|C:\\\\?Users\\)"
)
_PRIVATE_KEY_PATTERN = re.compile(r"BEGIN [A-Z0-9 ]*PRIVATE KEY")


class GateError(Exception):
    """An archive could not be built or read; the gate cannot give a verdict."""


def normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


@dataclass(frozen=True, slots=True)
class WheelFacts:
    distribution: str
    top_level: frozenset[str]
    requires: tuple[str, ...]
    engine_importers: tuple[str, ...] = ()
    symlinks: tuple[str, ...] = ()
    forbidden_files: tuple[str, ...] = ()
    path_leaks: tuple[str, ...] = ()
    secret_leaks: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SdistFacts:
    distribution: str
    root_prefix: str
    member_paths: tuple[str, ...]
    symlinks: tuple[str, ...]
    forbidden_files: tuple[str, ...]
    disallowed_paths: tuple[str, ...]
    requires: tuple[str, ...]
    engine_importers: tuple[str, ...]
    path_leaks: tuple[str, ...]
    secret_leaks: tuple[str, ...]


def _is_type_checking_guard(test: ast.expr) -> bool:
    return (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
        isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
    )


def _has_module_level_engine_import(stmts: list[ast.stmt]) -> bool:
    for node in stmts:
        if isinstance(node, ast.Import):
            roots = {alias.name.split(".")[0] for alias in node.names}
            if roots & CORE_IMPORT_ROOTS:
                return True
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module.split(".")[0] in CORE_IMPORT_ROOTS:
                return True
        elif isinstance(node, ast.If):
            if _is_type_checking_guard(node.test):
                if _has_module_level_engine_import(node.orelse):
                    return True
            elif _has_module_level_engine_import(node.body) or _has_module_level_engine_import(
                node.orelse
            ):
                return True
        elif isinstance(node, (ast.Try, ast.TryStar)):
            branches = [*node.body, *node.orelse, *node.finalbody]
            for handler in node.handlers:
                branches.extend(handler.body)
            if _has_module_level_engine_import(branches):
                return True
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            if _has_module_level_engine_import(node.body):
                return True
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            if _has_module_level_engine_import(node.body) or _has_module_level_engine_import(
                node.orelse
            ):
                return True
        elif isinstance(node, ast.Match):
            if any(_has_module_level_engine_import(case.body) for case in node.cases):
                return True
    return False


def module_level_engine_import(source: bytes) -> bool:
    """Return whether a module imports the private engine at module level."""
    return _has_module_level_engine_import(ast.parse(source).body)


def _is_forbidden_file(name: str) -> bool:
    parts = PurePosixPath(name).parts
    if not parts:
        return False
    for index, part in enumerate(parts):
        lower_part = part.lower()
        if lower_part.startswith(".") and not (
            index == len(parts) - 1 and lower_part == ".env.example"
        ):
            return True
    lower = parts[-1].lower()
    if lower in FORBIDDEN_BASENAMES:
        return True
    return lower.endswith(FORBIDDEN_SUFFIXES)


def _scan_text_leaks(name: str, data: bytes) -> tuple[list[str], list[str]]:
    if b"\x00" in data[:8192]:
        return [], []
    text = data.decode("utf-8", errors="ignore")
    path_hits = [f"{name}: {match.group(0)}" for match in _LOCAL_PATH_PATTERN.finditer(text)]
    key_hits = [f"{name}: {match.group(0)}" for match in _PRIVATE_KEY_PATTERN.finditer(text)]
    return path_hits, key_hits


def _parse_metadata(metadata: str) -> tuple[str, list[str]]:
    distribution = ""
    requires: list[str] = []
    for line in metadata.splitlines():
        if line.startswith("Name: "):
            distribution = normalize(line.removeprefix("Name: ").strip())
        elif line.startswith("Requires-Dist: "):
            requires.append(line.removeprefix("Requires-Dist: ").strip())
    return distribution, requires


def _is_allowed_sdist_path(rel_path: str, allowed_top_level: frozenset[str]) -> bool:
    parts = PurePosixPath(rel_path).parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        return False
    if len(parts) == 1:
        return parts[0] in ALLOWED_SDIST_ROOT_FILES
    if len(parts) == 2 and parts[0].endswith(".egg-info"):
        return True
    if len(parts) >= 3 and parts[0] == "src":
        if len(parts) == 3 and parts[1].endswith(".egg-info"):
            return True
        return parts[1] in allowed_top_level
    return False


def _evaluate_common(
    distribution: str,
    declared_distribution: str,
    requires: tuple[str, ...],
    engine_importers: tuple[str, ...],
    symlinks: tuple[str, ...],
    forbidden_files: tuple[str, ...],
    path_leaks: tuple[str, ...],
    secret_leaks: tuple[str, ...],
) -> tuple[list[str], frozenset[str]]:
    failures: list[str] = []
    normalized = normalize(distribution)
    if declared_distribution != normalized:
        failures.append(
            f"distribution Name is {declared_distribution!r}, expected {distribution!r}"
        )
    allowed = ALLOWED_TOP_LEVEL.get(normalized)
    if allowed is None:
        failures.append(f"{distribution!r} is not a known public distribution")
        allowed = frozenset()
    for link in symlinks:
        failures.append(f"symlink or link entry {link!r} must not ship in {distribution}")
    for item in forbidden_files:
        failures.append(f"forbidden file {item!r} must not ship in {distribution}")
    for module in engine_importers:
        failures.append(f"{module} imports the private engine at module level")
    for leak in path_leaks:
        failures.append(f"local path leak in {leak}")
    for leak in secret_leaks:
        failures.append(f"private key header leak in {leak}")
    for requirement in requires:
        match = _REQUIREMENT_NAME.match(requirement)
        if match is None:
            failures.append(f"unparseable Requires-Dist {requirement!r}")
            continue
        dependency = normalize(match.group(1))
        if dependency in CORE_DISTRIBUTIONS:
            failures.append(f"depends on the core distribution {dependency!r}: {requirement}")
    return failures, allowed


def inspect_wheel(path: Path) -> WheelFacts:
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise GateError(f"cannot read wheel {path}: {exc}") from exc
    with archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        metadata_names = [
            n for n in names if n.endswith(".dist-info/METADATA") and n.count("/") == 1
        ]
        if len(metadata_names) != 1:
            raise GateError(f"{path.name} has {len(metadata_names)} METADATA files, expected 1")
        metadata = archive.read(metadata_names[0]).decode("utf-8")
        symlinks = tuple(
            sorted(
                info.filename
                for info in infos
                if stat.S_ISLNK((info.external_attr >> 16) & 0o170000)
            )
        )
        symlink_set = set(symlinks)
        forbidden_files_list = [n for n in names if _is_forbidden_file(n)]
        for name in names:
            pure = PurePosixPath(name)
            if pure.is_absolute() or ".." in pure.parts:
                forbidden_files_list.append(name)
        forbidden_files = tuple(sorted(set(forbidden_files_list)))
        engine_importers_list: list[str] = []
        path_leaks: list[str] = []
        secret_leaks: list[str] = []
        try:
            for name in sorted(names):
                if name.endswith("/") or name in symlink_set:
                    continue
                raw = archive.read(name)
                p_hits, k_hits = _scan_text_leaks(name, raw)
                path_leaks.extend(p_hits)
                secret_leaks.extend(k_hits)
                if name.endswith(".py") and module_level_engine_import(raw):
                    engine_importers_list.append(name)
        except SyntaxError as exc:
            raise GateError(f"{path.name} ships an unparseable module: {exc}") from exc
    top_level = frozenset(
        n.split("/", 1)[0] for n in names if not n.split("/", 1)[0].endswith(".dist-info")
    )
    distribution, requires = _parse_metadata(metadata)
    return WheelFacts(
        distribution=distribution,
        top_level=top_level,
        requires=tuple(requires),
        engine_importers=tuple(engine_importers_list),
        symlinks=symlinks,
        forbidden_files=forbidden_files,
        path_leaks=tuple(path_leaks),
        secret_leaks=tuple(secret_leaks),
    )


def inspect_sdist(path: Path, distribution: str) -> SdistFacts:
    try:
        archive = tarfile.open(path, "r:gz")
    except (OSError, tarfile.TarError) as exc:
        raise GateError(f"cannot read sdist {path}: {exc}") from exc
    normalized = normalize(distribution)
    allowed_top_level = ALLOWED_TOP_LEVEL.get(normalized, frozenset())
    member_paths: list[str] = []
    symlinks: list[str] = []
    forbidden_files: list[str] = []
    disallowed_paths: list[str] = []
    engine_importers: list[str] = []
    path_leaks: list[str] = []
    secret_leaks: list[str] = []
    roots: set[str] = set()
    pkg_info_text: str | None = None

    with archive:
        for member in archive.getmembers():
            raw_name = member.name
            while raw_name.startswith("./"):
                raw_name = raw_name[2:]
            if not raw_name:
                continue
            pure = PurePosixPath(raw_name)
            if pure.is_absolute() or ".." in pure.parts:
                disallowed_paths.append(member.name)
                continue
            roots.add(pure.parts[0])
            if member.issym() or member.islnk():
                symlinks.append(member.name)
                continue
            if member.isdir():
                continue
            if not member.isfile():
                forbidden_files.append(member.name)
                continue
            if len(pure.parts) < 2:
                disallowed_paths.append(member.name)
                continue
            rel_path = "/".join(pure.parts[1:])
            member_paths.append(rel_path)
            if _is_forbidden_file(rel_path):
                forbidden_files.append(rel_path)
            if not _is_allowed_sdist_path(rel_path, allowed_top_level):
                disallowed_paths.append(rel_path)
            extracted = archive.extractfile(member)
            if extracted is None:
                raise GateError(f"cannot extract {member.name} from {path.name}")
            data = extracted.read()
            if rel_path == "PKG-INFO":
                pkg_info_text = data.decode("utf-8", errors="replace")
            p_hits, k_hits = _scan_text_leaks(rel_path, data)
            path_leaks.extend(p_hits)
            secret_leaks.extend(k_hits)
            if rel_path.endswith(".py"):
                try:
                    if module_level_engine_import(data):
                        engine_importers.append(rel_path)
                except SyntaxError as exc:
                    raise GateError(f"{path.name} ships an unparseable module: {exc}") from exc

    if len(roots) != 1:
        raise GateError(f"{path.name} has roots {sorted(roots)}, expected exactly 1 root")
    if pkg_info_text is None:
        raise GateError(f"{path.name} is missing root PKG-INFO")
    declared_dist, requires = _parse_metadata(pkg_info_text)
    return SdistFacts(
        distribution=declared_dist,
        root_prefix=next(iter(roots)),
        member_paths=tuple(sorted(member_paths)),
        symlinks=tuple(sorted(symlinks)),
        forbidden_files=tuple(sorted(forbidden_files)),
        disallowed_paths=tuple(sorted(disallowed_paths)),
        requires=tuple(requires),
        engine_importers=tuple(sorted(engine_importers)),
        path_leaks=tuple(path_leaks),
        secret_leaks=tuple(secret_leaks),
    )


def evaluate(facts: WheelFacts, distribution: str) -> tuple[list[str], list[str]]:
    """Return (failures, warnings) for one wheel."""
    failures, allowed = _evaluate_common(
        distribution=distribution,
        declared_distribution=facts.distribution,
        requires=facts.requires,
        engine_importers=facts.engine_importers,
        symlinks=facts.symlinks,
        forbidden_files=facts.forbidden_files,
        path_leaks=facts.path_leaks,
        secret_leaks=facts.secret_leaks,
    )
    for module in sorted(facts.top_level - allowed):
        failures.append(f"top-level module {module!r} must not ship in {distribution}")
    return failures, []


def evaluate_sdist(facts: SdistFacts, distribution: str) -> tuple[list[str], list[str]]:
    """Return (failures, warnings) for one sdist."""
    failures, _ = _evaluate_common(
        distribution=distribution,
        declared_distribution=facts.distribution,
        requires=facts.requires,
        engine_importers=facts.engine_importers,
        symlinks=facts.symlinks,
        forbidden_files=facts.forbidden_files,
        path_leaks=facts.path_leaks,
        secret_leaks=facts.secret_leaks,
    )
    for path in facts.disallowed_paths:
        failures.append(f"disallowed sdist path {path!r} must not ship in {distribution}")
    return failures, []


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
            if isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Constant)
            and any(isinstance(t, ast.Name) and t.id == "__version__" for t in node.targets)
        ]
        if versions != [version]:
            raise GateError(f"{name}.__version__ must match {version}")


def build_distributions(package: str, outdir: Path) -> tuple[Path, Path]:
    package_dir = REPO_ROOT / "packages" / package
    pkg_out = outdir / package  # one directory per package: archive names share prefixes
    result = subprocess.run(
        [sys.executable, "-m", "build", "--outdir", str(pkg_out), str(package_dir)],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise GateError(f"build failed for {package}:\n{result.stderr.strip()[-2000:]}")
    wheels = sorted(pkg_out.glob("*.whl"))
    sdists = sorted(pkg_out.glob("*.tar.gz"))
    if len(wheels) != 1:
        raise GateError(f"expected one wheel for {package}, found {wheels}")
    if len(sdists) != 1:
        raise GateError(f"expected one sdist for {package}, found {sdists}")
    return wheels[0], sdists[0]


def _print_report(label: str, artifact: Path, failures: list[str], warnings: list[str]) -> bool:
    for warning in warnings:
        print(f"WARN  {label}: {warning}")
    for failure in failures:
        print(f"FAIL  {label}: {failure}")
    if not failures:
        print(f"PASS  {label}: {artifact.name}")
    return not failures


def report(distribution: str, wheel: Path) -> bool:
    failures, warnings = evaluate(inspect_wheel(wheel), distribution)
    return _print_report(distribution, wheel, failures, warnings)


def report_sdist(distribution: str, sdist: Path) -> bool:
    failures, warnings = evaluate_sdist(inspect_sdist(sdist, distribution), distribution)
    return _print_report(distribution, sdist, failures, warnings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Public wheel and sdist gate for the AdaptOrch packages."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--package", nargs="+", help="package directory names under packages/")
    group.add_argument("--wheel", type=Path, help="inspect an already-built wheel")
    group.add_argument("--sdist", type=Path, help="inspect an already-built sdist (.tar.gz)")
    parser.add_argument("--distribution", help="distribution name for --wheel or --sdist")
    args = parser.parse_args(argv)

    ok = True
    try:
        if args.wheel is not None:
            if not args.distribution:
                parser.error("--wheel requires --distribution")
            ok = report(args.distribution, args.wheel)
        elif args.sdist is not None:
            if not args.distribution:
                parser.error("--sdist requires --distribution")
            ok = report_sdist(args.distribution, args.sdist)
        else:
            check_client_versions(REPO_ROOT)
            with tempfile.TemporaryDirectory() as tmp:
                for package in args.package:
                    wheel, sdist = build_distributions(package, Path(tmp))
                    wheel_ok = report(package, wheel)
                    sdist_ok = report_sdist(package, sdist)
                    ok = wheel_ok and sdist_ok and ok
    except GateError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
