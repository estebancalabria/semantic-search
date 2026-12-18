import pytest

from models.metadata_model import MetadataModel


def test_metadata_model_serializes_and_detects_reindex() -> None:
    metadata = MetadataModel(
        model="intfloat/multilingual-e5-small",
        schema_version=1,
        last_run_started_at="2026-01-01T12:30:00+00:00",
        chunk_size=1000,
        chunk_overlap=150,
    )

    metadata.validate()

    assert metadata.to_dict() == {
        "model": "intfloat/multilingual-e5-small",
        "schema_version": "1",
        "chunk_size": "1000",
        "chunk_overlap": "150",
        "last_run_started_at": "2026-01-01T12:30:00+00:00",
    }
    assert metadata.requires_reindex(metadata.model, 1000, 150) is False
    assert metadata.requires_reindex(metadata.model, 500, 75) is True


@pytest.mark.parametrize(
    "overrides",
    [
        {"model": ""},
        {"schema_version": 0},
        {"chunk_size": 0},
        {"chunk_overlap": -1},
        {"chunk_overlap": 1000},
        {"last_run_started_at": "2026-01-01T12:30:00"},
    ],
)
def test_metadata_model_rejects_invalid_configuration(
    overrides: dict[str, object],
) -> None:
    values = {
        "model": "model",
        "schema_version": 1,
        "last_run_started_at": None,
        "chunk_size": 1000,
        "chunk_overlap": 150,
    }
    values.update(overrides)

    with pytest.raises(ValueError):
        MetadataModel(**values).validate()
