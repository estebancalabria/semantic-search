import pytest

from document_processing.text_cleaner import TextCleaner


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Cafe\u0301", "Café"),
        ("  Uno\t dos  \r\n\r\n\r\n  Tres   ", "Uno dos\n\nTres"),
        ("A\u0000B\u0007C\nD", "ABC\nD"),
        (
            "La auto-\nmatización conserva el contexto.",
            "La automatización conserva el contexto.",
        ),
        ("estado-del-arte y costo-beneficio", "estado-del-arte y costo-beneficio"),
        (
            "Un sistema de\nbienestar-social mantiene su estructura.",
            "Un sistema de\nbienestar-social mantiene su estructura.",
        ),
        (
            "El servicio auto-\nprogramable debe revisarse.",
            "El servicio auto-\nprogramable debe revisarse.",
        ),
        (
            "La automatización mejora procesos. La auto-\n"
            "matización conserva el contexto.",
            "La automatización mejora procesos. La automatización conserva el contexto.",
        ),
        (
            "La IA, con Mayúsculas y PUNTUACIÓN, sirve de ayuda.",
            "La IA, con Mayúsculas y PUNTUACIÓN, sirve de ayuda.",
        ),
        (" \t\r\n ", ""),
    ],
)
def test_text_cleaner_is_conservative(source: str, expected: str) -> None:
    assert TextCleaner().clean(source) == expected
