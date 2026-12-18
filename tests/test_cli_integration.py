from pathlib import Path

from typer.testing import CliRunner

import cli.commands as commands
from config import Config


runner = CliRunner()


def test_cli_020_real_model_integration(
    tmp_path: Path,
    monkeypatch,
) -> None:
    root = tmp_path / "semantic_test"
    root.mkdir()
    documents = {
        "ia.txt": (
            "El aprendizaje automático permite identificar patrones en conjuntos "
            "de datos. Los algoritmos analizan ejemplos para construir modelos "
            "capaces de realizar predicciones."
        ),
        "seguridad.txt": (
            "La autenticación multifactor agrega una capa adicional de protección "
            "a las cuentas. Para ingresar, el usuario debe proporcionar más de "
            "una forma de verificación de identidad."
        ),
        "redes.txt": (
            "Los routers permiten conectar redes informáticas diferentes. Estos "
            "dispositivos encaminan paquetes de datos entre redes utilizando "
            "información de direccionamiento."
        ),
    }
    for name, text in documents.items():
        (root / name).write_text(text, encoding="utf-8")
    config = Config(storage_path=tmp_path / "storage")
    monkeypatch.setattr(commands, "Config", lambda: config)

    result = runner.invoke(
        commands.app,
        [
            "¿Cómo se puede impedir que una persona ingrese a una cuenta sin "
            "demostrar su identidad?",
            "--path",
            str(root),
            "--top",
            "3",
            "--show-chunks",
        ],
    )

    assert result.exit_code == 0, result.stderr
    first_block = result.stdout.split("Resultado 2", maxsplit=1)[0]
    assert "seguridad.txt" in first_block
    assert "Resultado 1" in first_block
    assert "Fragmento 1" in first_block


def test_cli_021_fast_reuses_persisted_index(
    tmp_path: Path,
    monkeypatch,
) -> None:
    root = tmp_path / "documents"
    root.mkdir()
    document = root / "persistente.txt"
    document.write_text(
        "La autenticación multifactor protege las cuentas de accesos no autorizados.",
        encoding="utf-8",
    )
    config = Config(storage_path=tmp_path / "storage")
    monkeypatch.setattr(commands, "Config", lambda: config)

    first = runner.invoke(
        commands.app,
        ["protección de cuentas", "--path", str(root)],
    )
    assert first.exit_code == 0, first.stderr

    document.unlink()
    second = runner.invoke(
        commands.app,
        ["protección de cuentas", "--path", str(root), "--fast"],
    )

    assert second.exit_code == 0, second.stderr
    assert "persistente.txt" in second.stdout
