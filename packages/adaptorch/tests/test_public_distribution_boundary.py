"""No public package may silently reintroduce the private engine."""

from __future__ import annotations

import io
import stat
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

GATE = Path(__file__).resolve().parents[3] / "scripts" / "check_public_wheels.py"


@pytest.mark.parametrize(
    ("distribution", "module", "requirement"),
    [
        ("adaptorch-mcp", "adaptorch_mcp/__init__.py", "adaptorch[api]>=0.1.0"),
        ("adaptorch-client", "adaptorch_client/__init__.py", "adaptorch_core>=0.1.0"),
        ("adaptorch", "adaptorch-9.9.9.data/purelib/adaptorch/engine.py", None),
    ],
)
def test_public_gate_rejects_core_dependency_or_relocated_code(
    tmp_path: Path, distribution: str, module: str, requirement: str | None
) -> None:
    wheel = tmp_path / "candidate.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr(module, "")
        metadata = f"Metadata-Version: 2.4\nName: {distribution}\nVersion: 9.9.9\n"
        if requirement is not None:
            metadata += f"Requires-Dist: {requirement}\n"
        archive.writestr(f"{distribution}-9.9.9.dist-info/METADATA", metadata)

    result = subprocess.run(
        [sys.executable, str(GATE), "--wheel", str(wheel), "--distribution", distribution],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1, result.stdout + result.stderr
    assert "FAIL" in result.stdout
    assert "PASS" not in result.stdout


def _gate(
    tmp_path: Path,
    distribution: str,
    files: dict[str, str],
) -> subprocess.CompletedProcess[str]:
    wheel = tmp_path / "candidate.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        for name, source in files.items():
            archive.writestr(name, source)
        archive.writestr(
            f"{distribution}-9.9.9.dist-info/METADATA",
            f"Metadata-Version: 2.4\nName: {distribution}\nVersion: 9.9.9\n",
        )
    return subprocess.run(
        [sys.executable, str(GATE), "--wheel", str(wheel), "--distribution", distribution],
        capture_output=True,
        text=True,
        check=False,
    )


def _sdist_gate(
    tmp_path: Path,
    distribution: str,
    files: dict[str, bytes],
    *,
    requires: str = "",
    symlink: tuple[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    root = f"{distribution.replace('-', '_')}-9.9.9"
    sdist = tmp_path / f"{root}.tar.gz"
    pkg_info = (
        f"Metadata-Version: 2.4\nName: {distribution}\nVersion: 9.9.9\n{requires}"
    ).encode()
    with tarfile.open(sdist, "w:gz") as archive:
        all_files = {
            "PKG-INFO": pkg_info,
            "LICENSE": b"Proprietary\n",
            "pyproject.toml": b"[project]\nname='x'\n",
            **files,
        }
        for rel_path, data in all_files.items():
            info = tarfile.TarInfo(f"{root}/{rel_path}")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
        if symlink is not None:
            link_path, target = symlink
            link = tarfile.TarInfo(f"{root}/{link_path}")
            link.type = tarfile.SYMTYPE
            link.linkname = target
            archive.addfile(link)
    return subprocess.run(
        [sys.executable, str(GATE), "--sdist", str(sdist), "--distribution", distribution],
        capture_output=True,
        text=True,
        check=False,
    )


def test_public_gate_rejects_module_level_engine_import(tmp_path: Path) -> None:
    result = _gate(
        tmp_path,
        "adaptorch-mcp",
        {"adaptorch_mcp/hardening.py": "from adaptorch.mcp_server import AdaptOrchMCPServer\n"},
    )

    assert result.returncode == 1, result.stdout + result.stderr
    assert "adaptorch_mcp/hardening.py imports the private engine" in result.stdout


def test_public_gate_allows_guarded_function_level_engine_probe(tmp_path: Path) -> None:
    probe = (
        "def probe():\n"
        "    try:\n"
        "        import adaptorch.hosted_hint\n"
        "    except ImportError:\n"
        "        return None\n"
    )
    result = _gate(tmp_path, "adaptorch-mcp", {"adaptorch_mcp/doctor.py": probe})

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.startswith("PASS")


def test_public_gate_accepts_clean_sdists(tmp_path: Path) -> None:
    meta_dir = tmp_path / "meta"
    meta_dir.mkdir()
    meta = _sdist_gate(meta_dir, "adaptorch", {"MANIFEST.in": b"prune tests\n"})
    mcp_dir = tmp_path / "mcp"
    mcp_dir.mkdir()
    mcp = _sdist_gate(
        mcp_dir,
        "adaptorch-mcp",
        {
            "MANIFEST.in": b"prune tests\nprune legacy\n",
            "src/adaptorch_mcp/__init__.py": b"__version__ = '9.9.9'\n",
            "src/adaptorch_mcp.egg-info/PKG-INFO": b"Name: adaptorch-mcp\n",
        },
    )
    assert meta.returncode == 0, meta.stdout + meta.stderr
    assert meta.stdout.startswith("PASS")
    assert mcp.returncode == 0, mcp.stdout + mcp.stderr
    assert mcp.stdout.startswith("PASS")


def test_public_gate_rejects_disallowed_sdist_paths(tmp_path: Path) -> None:
    for case, distribution, files, marker in (
        ("tests", "adaptorch-mcp", {"tests/test_leak.py": b"x = 1\n"}, "tests/test_leak.py"),
        ("legacy", "adaptorch-mcp", {"legacy/bridge.py": b"x = 1\n"}, "legacy/bridge.py"),
        ("meta_src", "adaptorch", {"src/adaptorch/__init__.py": b""}, "src/adaptorch/__init__.py"),
    ):
        case_dir = tmp_path / case
        case_dir.mkdir()
        result = _sdist_gate(case_dir, distribution, files)
        assert result.returncode == 1, result.stdout + result.stderr
        assert marker in result.stdout


def test_public_gate_rejects_sdist_symlink(tmp_path: Path) -> None:
    result = _sdist_gate(
        tmp_path,
        "adaptorch-mcp",
        {"src/adaptorch_mcp/__init__.py": b""},
        symlink=("src/adaptorch_mcp/link.py", "/etc/passwd"),
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert "symlink" in result.stdout


@pytest.mark.parametrize("filename", ["src/adaptorch_mcp/ext.so", "src/adaptorch_mcp/mod.pyc"])
def test_public_gate_rejects_sdist_binary_or_bytecode(tmp_path: Path, filename: str) -> None:
    result = _sdist_gate(tmp_path, "adaptorch-mcp", {filename: b"\x00\x01"})
    assert result.returncode == 1, result.stdout + result.stderr
    assert "forbidden file" in result.stdout


def test_public_gate_rejects_sdist_core_dep_and_module_import(tmp_path: Path) -> None:
    dep_dir = tmp_path / "dep"
    dep_dir.mkdir()
    dep = _sdist_gate(
        dep_dir, "adaptorch-mcp", {}, requires="Requires-Dist: adaptorch[api]>=0.1.0\n"
    )
    assert dep.returncode == 1, dep.stdout + dep.stderr
    assert "depends on the core distribution 'adaptorch'" in dep.stdout

    imp_dir = tmp_path / "imp"
    imp_dir.mkdir()
    imp = _sdist_gate(
        imp_dir,
        "adaptorch-mcp",
        {"src/adaptorch_mcp/bad.py": b"from adaptorch.router import TopologyRouter\n"},
    )
    assert imp.returncode == 1, imp.stdout + imp.stderr
    assert "imports the private engine at module level" in imp.stdout


def test_public_gate_rejects_wheel_binary_bytecode_and_symlink(tmp_path: Path) -> None:
    for filename in ("adaptorch_mcp/ext.so", "adaptorch_mcp/mod.pyc"):
        res = _gate(tmp_path, "adaptorch-mcp", {filename: ""})
        assert res.returncode == 1, res.stdout + res.stderr
        assert "forbidden file" in res.stdout

    wheel = tmp_path / "symlink.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        info = zipfile.ZipInfo("adaptorch_mcp/link.py")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, "/etc/passwd")
        archive.writestr(
            "adaptorch_mcp-9.9.9.dist-info/METADATA",
            "Metadata-Version: 2.4\nName: adaptorch-mcp\nVersion: 9.9.9\n",
        )
    sym_res = subprocess.run(
        [sys.executable, str(GATE), "--wheel", str(wheel), "--distribution", "adaptorch-mcp"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert sym_res.returncode == 1, sym_res.stdout + sym_res.stderr
    assert "symlink" in sym_res.stdout


def test_public_gate_rejects_local_paths_and_private_key_headers(tmp_path: Path) -> None:
    key_header = "BEGIN " + "PRIVATE KEY"
    host_path = "/" + "home" + "/dev/workspace"

    wheel_dir = tmp_path / "wheel"
    wheel_dir.mkdir()
    w_path = _gate(wheel_dir, "adaptorch-mcp", {"adaptorch_mcp/a.py": f"P = '{host_path}'\n"})
    assert w_path.returncode == 1, w_path.stdout + w_path.stderr
    assert "local path leak" in w_path.stdout

    w_key = _gate(wheel_dir, "adaptorch-mcp", {"adaptorch_mcp/a.py": f"K = '{key_header}'\n"})
    assert w_key.returncode == 1, w_key.stdout + w_key.stderr
    assert "private key header leak" in w_key.stdout

    sdist_dir = tmp_path / "sdist"
    sdist_dir.mkdir()
    s_path = _sdist_gate(
        sdist_dir, "adaptorch-mcp", {"src/adaptorch_mcp/a.py": f"P = '{host_path}'\n".encode()}
    )
    assert s_path.returncode == 1, s_path.stdout + s_path.stderr
    assert "local path leak" in s_path.stdout

    s_key = _sdist_gate(
        sdist_dir, "adaptorch-mcp", {"src/adaptorch_mcp/a.py": f"K = '{key_header}'\n".encode()}
    )
    assert s_key.returncode == 1, s_key.stdout + s_key.stderr
    assert "private key header leak" in s_key.stdout


def test_public_gate_rejects_hidden_dotfiles_in_wheel_and_sdist(tmp_path: Path) -> None:
    wheel_dir = tmp_path / "wheel"
    wheel_dir.mkdir()
    w_dot = _gate(wheel_dir, "adaptorch-mcp", {"adaptorch_mcp/.env.local": "TOKEN=x\n"})
    assert w_dot.returncode == 1, w_dot.stdout + w_dot.stderr
    assert "forbidden file" in w_dot.stdout

    sdist_dir = tmp_path / "sdist"
    sdist_dir.mkdir()
    s_dot = _sdist_gate(sdist_dir, "adaptorch-mcp", {"src/adaptorch_mcp/.pypirc": b"[pypi]\n"})
    assert s_dot.returncode == 1, s_dot.stdout + s_dot.stderr
    assert "forbidden file" in s_dot.stdout


def test_public_gate_rejects_nested_hidden_dirs_and_try_imports_and_dot_slash_traversal(
    tmp_path: Path,
) -> None:
    wheel_dir = tmp_path / "wheel"
    wheel_dir.mkdir()
    w_res = _gate(
        wheel_dir,
        "adaptorch-mcp",
        {
            "adaptorch_mcp/.git/config": "[core]\n",
            "adaptorch_mcp/mod.py": "try:\n    import adaptorch\nexcept ImportError:\n    pass\n",
        },
    )
    assert w_res.returncode == 1, w_res.stdout + w_res.stderr
    assert "forbidden file" in w_res.stdout
    assert "imports the private engine at module level" in w_res.stdout

    ok_dir = tmp_path / "ok"
    ok_dir.mkdir()
    ok_res = _gate(
        ok_dir,
        "adaptorch-mcp",
        {
            "adaptorch_mcp/types.py": (
                "from typing import TYPE_CHECKING\n"
                "if TYPE_CHECKING:\n"
                "    import adaptorch\n"
            ),
        },
    )
    assert ok_res.returncode == 0, ok_res.stdout + ok_res.stderr

    sdist = tmp_path / "traversal.tar.gz"
    with tarfile.open(sdist, "w:gz") as archive:
        for name, data in (
            (
                "adaptorch_mcp-9.9.9/PKG-INFO",
                b"Metadata-Version: 2.4\nName: adaptorch-mcp\nVersion: 9.9.9\n",
            ),
            ("adaptorch_mcp-9.9.9/LICENSE", b"Proprietary\n"),
            ("./../adaptorch_mcp-9.9.9/pyproject.toml", b"[project]\n"),
            ("adaptorch_mcp-9.9.9/src/adaptorch_mcp/.git/config", b"[core]\n"),
        ):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    s_res = subprocess.run(
        [sys.executable, str(GATE), "--sdist", str(sdist), "--distribution", "adaptorch-mcp"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert s_res.returncode == 1, s_res.stdout + s_res.stderr
    assert "disallowed sdist path" in s_res.stdout
    assert "forbidden file" in s_res.stdout

