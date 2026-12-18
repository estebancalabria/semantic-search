from pathlib import Path

import pytest

import config
from config import Config


def test_config_defaults() -> None:
    configuration = Config()

    assert configuration.get_default_model() == "intfloat/multilingual-e5-small"
    assert configuration.get_chunk_size() == 1000
    assert configuration.get_chunk_overlap() == 150
    assert configuration.get_max_file_size() == 100 * 1024 * 1024
    assert configuration.get_default_top() == 5
    assert configuration.get_supported_extensions() == (
        ".pdf",
        ".docx",
        ".pptx",
        ".md",
        ".txt",
    )


@pytest.mark.parametrize(
    ("chunk_size", "chunk_overlap"),
    [(0, 0), (100, -1), (100, 100), (100, 101)],
)
def test_config_rejects_invalid_chunking(
    chunk_size: int,
    chunk_overlap: int,
) -> None:
    with pytest.raises(ValueError):
        Config(chunk_size=chunk_size, chunk_overlap=chunk_overlap)


def test_storage_path_is_stable_and_isolated_by_model(tmp_path: Path) -> None:
    configuration = Config(storage_path=tmp_path / "storage")

    first = configuration.get_storage_path("organization/model")
    second = configuration.get_storage_path("organization/model")
    other = configuration.get_storage_path("organization/other")

    assert first == second
    assert first != other
    assert first.parent == (tmp_path / "storage").resolve()
    assert ".." not in first.parts


def test_persistence_paths_are_side_effect_free(tmp_path: Path) -> None:
    storage = tmp_path / "storage"
    configuration = Config(storage_path=storage)

    catalog_path = configuration.get_catalog_path("organization/model")
    vector_path = configuration.get_vector_store_path("organization/model")

    assert catalog_path == configuration.get_storage_path("organization/model") / (
        "catalog.sqlite3"
    )
    assert vector_path == configuration.get_storage_path("organization/model") / "chroma"
    assert not storage.exists()


def test_windows_storage_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(config.sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    assert Config().get_storage_base_path() == tmp_path / "semantic-search"


def test_linux_storage_path_uses_xdg_data_home(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(config.sys, "platform", "linux")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))

    assert Config().get_storage_base_path() == tmp_path / "semantic-search"


def test_linux_storage_path_falls_back_to_user_share(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(config.sys, "platform", "linux")
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))

    assert Config().get_storage_base_path() == (
        tmp_path / ".local" / "share" / "semantic-search"
    )


def test_macos_storage_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(config.sys, "platform", "darwin")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))

    assert Config().get_storage_base_path() == (
        tmp_path / "Library" / "Application Support" / "semantic-search"
    )


def test_config_rejects_empty_model_name_and_invalid_limits() -> None:
    with pytest.raises(ValueError):
        Config(default_model=" ")
    with pytest.raises(ValueError):
        Config(max_file_size=0)
    with pytest.raises(ValueError):
        Config(default_top=0)
    with pytest.raises(ValueError):
        Config().get_storage_path(" ")
