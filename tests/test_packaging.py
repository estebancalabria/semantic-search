import os
import sqlite3
import subprocess
import sysconfig
from importlib.metadata import entry_points, version
from pathlib import Path


def test_console_script_is_registered() -> None:
    scripts = {
        entry.name: entry.value
        for entry in entry_points(group="console_scripts")
        if entry.dist and entry.dist.name == "semantic-search"
    }

    assert scripts == {"semantic-search": "app:main"}


def test_console_script_help_runs_outside_repository(tmp_path: Path) -> None:
    scripts_path = Path(sysconfig.get_path("scripts"))
    executable = scripts_path / (
        "semantic-search.exe" if os.name == "nt" else "semantic-search"
    )

    result = subprocess.run(
        [str(executable), "--help"],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "semantic-search" in result.stdout
    assert "Local semantic document search." in result.stdout


def test_console_script_version_is_real_and_side_effect_free(
    tmp_path: Path,
) -> None:
    scripts_path = Path(sysconfig.get_path("scripts"))
    executable = scripts_path / (
        "semantic-search.exe" if os.name == "nt" else "semantic-search"
    )
    external = tmp_path / "external"
    storage = tmp_path / "storage"
    external.mkdir()
    environment = os.environ.copy()
    environment["LOCALAPPDATA"] = str(storage)

    result = subprocess.run(
        [str(executable), "--version", "--model", "organization/model"],
        cwd=external,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "SEMANTIC SEARCH" in result.stdout
    assert version("semantic-search") == "1.0.0.0"
    assert "1.0.0.0" in result.stdout
    assert sqlite3.sqlite_version in result.stdout
    assert version("chromadb") in result.stdout
    assert "catalog.sqlite3" in result.stdout
    assert "chroma" in result.stdout
    assert not storage.exists()
