import codecs
from pathlib import Path

import pytest

from document_processing.txt_processor import TxtProcessor


@pytest.mark.parametrize(
    ("name", "data", "expected"),
    [
        (
            "utf8_prueba.txt",
            "Búsqueda semántica en español: información útil.".encode("utf-8"),
            "Búsqueda semántica en español: información útil.",
        ),
        (
            "utf8_bom_prueba.txt",
            codecs.BOM_UTF8 + "Primera línea.\nSegunda línea.".encode("utf-8"),
            "Primera línea.\nSegunda línea.",
        ),
        (
            "utf16_bom_prueba.txt",
            "Niñez\nInformación".encode("utf-16"),
            "Niñez\nInformación",
        ),
        (
            "cp1252_prueba.txt",
            "Cotización: 25 € en 2026.".encode("cp1252"),
            "Cotización: 25 € en 2026.",
        ),
    ],
)
def test_txt_extraction_detects_supported_encodings(
    tmp_path: Path,
    name: str,
    data: bytes,
    expected: str,
) -> None:
    path = tmp_path / name
    path.write_bytes(data)

    extracted = TxtProcessor().extract(str(path.resolve()))

    assert extracted == [{"text": expected}]


def test_txt_extraction_rejects_ambiguous_bytes(tmp_path: Path) -> None:
    path = tmp_path / "ambiguo.txt"
    path.write_bytes(b"\x81\x8d\x8f\x90")

    with pytest.raises(UnicodeError):
        TxtProcessor().extract(str(path.resolve()))
