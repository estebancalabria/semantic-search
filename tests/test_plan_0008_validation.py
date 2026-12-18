import hashlib
import os
import sqlite3
import subprocess
import sys
import sysconfig
from pathlib import Path

import pymupdf
import pytest
from docx import Document
from pptx import Presentation

import index_synchronizer
from catalog.tracked_files import FileCatalog
from config import Config
from file_system import FileSystem
from index_synchronizer import IndexSynchronizer


class DeterministicEmbeddingModel:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def count_tokens(self, text: str, input_type: str = "passage") -> int:
        return len(text)

    def get_max_tokens(self) -> int:
        return 100_000

    def encode_batch(
        self,
        texts: list[str],
        input_type: str = "passage",
    ) -> list[list[float]]:
        return [
            [
                float(sum(text.encode("utf-8")) % 997) / 997.0,
                float(len(text) % 991) / 991.0,
                1.0,
            ]
            for text in texts
        ]


def _write_pdf(path: Path, text: str) -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    document.save(path)
    document.close()


def _write_docx(path: Path, text: str) -> None:
    document = Document()
    document.add_paragraph(text)
    document.save(path)


def _write_pptx(path: Path, text: str) -> None:
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    box = slide.shapes.add_textbox(0, 0, presentation.slide_width, presentation.slide_height)
    box.text = text
    presentation.save(path)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _console_script() -> Path:
    return Path(sysconfig.get_path("scripts")) / (
        "semantic-search.exe" if os.name == "nt" else "semantic-search"
    )


def _read_latest_run(storage: Path) -> dict[str, object]:
    databases = list(storage.rglob("catalog.sqlite3"))
    assert len(databases) == 1
    with sqlite3.connect(databases[0]) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT * FROM runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
    assert row is not None
    return dict(row)


def test_installed_cli_indexes_all_five_formats_and_preserves_documents(
    tmp_path: Path,
) -> None:
    documents = tmp_path / "external cwd" / "documentos"
    documents.mkdir(parents=True)
    _write_pdf(
        documents / "seguridad.pdf",
        "La autenticación multifactor protege las cuentas contra accesos no autorizados.",
    )
    _write_docx(
        documents / "aprendizaje.docx",
        "El aprendizaje automático identifica patrones para realizar predicciones.",
    )
    _write_pptx(
        documents / "redes.pptx",
        "Los routers encaminan paquetes entre distintas redes de computadoras.",
    )
    (documents / "vectores.md").write_text(
        "# Bases de datos\n\nLas búsquedas vectoriales comparan embeddings.",
        encoding="utf-8",
    )
    (documents / "notas.txt").write_text(
        "Las copias incrementales conservan el trabajo ya indexado.",
        encoding="utf-8",
    )
    original_hashes = {
        path.resolve(): _sha256(path)
        for path in documents.iterdir()
        if path.is_file()
    }
    app_data = tmp_path / "isolated-app-data"
    external_cwd = tmp_path / "external cwd"
    environment = os.environ.copy()
    environment["LOCALAPPDATA"] = str(app_data)
    environment["TRANSFORMERS_OFFLINE"] = "1"
    environment["HF_HUB_OFFLINE"] = "1"
    command = [
        str(_console_script()),
        "¿Cómo se protegen las cuentas de accesos no autorizados?",
        "--path",
        "documentos",
        "--top",
        "5",
        "--show-chunks",
    ]

    first = subprocess.run(
        command,
        cwd=external_cwd,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert first.returncode == 0, first.stderr
    assert "seguridad.pdf" in first.stdout.split("\n\nResultado 2", 1)[0]
    first_run = _read_latest_run(app_data / "semantic-search")
    assert first_run["files_scanned"] == 5
    assert first_run["files_indexed"] == 5

    second = subprocess.run(
        command,
        cwd=external_cwd,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert second.returncode == 0, second.stderr
    second_run = _read_latest_run(app_data / "semantic-search")
    assert second_run["files_indexed"] == 0
    assert second_run["files_scanned"] == 5

    removed = documents / "seguridad.pdf"
    removed.unlink()
    fast = subprocess.run(
        [*command, "--fast"],
        cwd=external_cwd,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert fast.returncode == 0, fast.stderr
    assert "seguridad.pdf" in fast.stdout

    reindexed = subprocess.run(
        [*command, "--reindex"],
        cwd=external_cwd,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    assert reindexed.returncode == 0, reindexed.stderr
    assert "seguridad.pdf" not in reindexed.stdout
    assert {path: _sha256(path) for path in original_hashes if path.exists()} == {
        path: digest
        for path, digest in original_hashes.items()
        if path.exists()
    }
    assert not any(
        path.name in {"catalog.sqlite3", "chroma"}
        for path in documents.iterdir()
    )


def test_synchronizer_classifies_combined_document_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "documents"
    root.mkdir()
    (root / "empty.txt").write_bytes(b"")
    (root / "garbled.txt").write_bytes(b"\x81\x8d\x8f\x90")
    (root / "valid.txt").write_text("Documento válido y recuperable.", encoding="utf-8")
    (root / "too-large.txt").write_bytes(b"x" * 500_001)

    no_text = pymupdf.open()
    no_text.new_page()
    no_text.save(root / "no-text.pdf")
    no_text.close()

    encrypted = pymupdf.open()
    page = encrypted.new_page()
    page.insert_text((72, 72), "Documento cifrado.")
    encrypted.save(
        root / "encrypted.pdf",
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="secret",
        owner_pw="owner",
    )
    encrypted.close()

    monkeypatch.setattr(
        index_synchronizer,
        "EmbeddingModel",
        DeterministicEmbeddingModel,
    )
    config = Config(
        storage_path=tmp_path / "storage",
        max_file_size=500_000,
    )
    synchronizer = IndexSynchronizer(
        "test-model",
        config.get_chunk_size(),
        config.get_chunk_overlap(),
        config,
    )

    counters = synchronizer.synchronize(root)

    catalog = FileCatalog("test-model", config)
    files = {Path(file.path).name: file for file in catalog.list_all()}
    assert counters["files_scanned"] == 6
    assert files["empty.txt"].reason == "empty"
    assert files["no-text.pdf"].reason == "no_text"
    assert files["encrypted.pdf"].reason == "encrypted"
    assert files["garbled.txt"].reason == "garbled"
    assert files["too-large.txt"].reason == "too_large"
    assert files["valid.txt"].status == "ok"
    assert counters["files_failed"] == 1
    assert all(file.chunk_count == 0 for file in files.values() if file.status != "ok")
    catalog.close()


def test_model_write_lock_excludes_another_process(
    tmp_path: Path,
) -> None:
    storage = tmp_path / "storage"
    ready = tmp_path / "lock-ready.txt"
    child_code = """
import time
import sys
from config import Config
from file_system import FileSystem

storage, ready = sys.argv[1:]
with FileSystem(Config(storage_path=storage)).model_write_lock("test-model"):
    open(ready, "w", encoding="utf-8").write("ready")
    time.sleep(30)
"""
    child = subprocess.Popen(
        [
            sys.executable,
            "-c",
            child_code,
            str(storage),
            str(ready),
        ],
        cwd=Path(__file__).parents[1],
    )
    try:
        for _ in range(100):
            if ready.exists():
                break
            if child.poll() is not None:
                pytest.fail(
                    f"lock child exited unexpectedly with code {child.returncode}"
                )
            import time

            time.sleep(0.05)
        assert ready.exists()

        file_system = FileSystem(Config(storage_path=storage))
        with pytest.raises(RuntimeError, match="already running"):
            with file_system.model_write_lock("test-model"):
                pass
        with file_system.model_write_lock("other-model"):
            pass
    finally:
        child.terminate()
        child.wait(timeout=10)


def test_storage_path_failure_is_reported_without_fallback(tmp_path: Path) -> None:
    storage = tmp_path / "not-a-directory"
    storage.write_text("blocking file", encoding="utf-8")
    file_system = FileSystem(Config(storage_path=storage))

    with pytest.raises((FileExistsError, NotADirectoryError, OSError)):
        with file_system.model_write_lock("test-model"):
            pass

    assert storage.read_text(encoding="utf-8") == "blocking file"
