from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

from backend.app.database import init_db


class ExistingSchemaInspector:
    def __init__(self, missing_column=None):
        self.missing_column = missing_column

    def get_table_names(self):
        return list(init_db.Base.metadata.tables)

    def get_columns(self, table_name):
        columns = init_db.Base.metadata.tables[table_name].columns
        return [
            {"name": column.name}
            for column in columns
            if (table_name, column.name) != self.missing_column
        ]


def test_existing_postgresql_schema_is_validated_without_create_all(monkeypatch):
    monkeypatch.setattr(init_db, "engine", SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
    monkeypatch.setattr(init_db, "inspect", lambda _engine: ExistingSchemaInspector())
    monkeypatch.setattr(
        init_db.Base.metadata,
        "create_all",
        lambda **_kwargs: pytest.fail("create_all must not run against an existing PostgreSQL schema"),
    )

    init_db._prepare_schema()


def test_incomplete_postgresql_schema_requires_migration(monkeypatch):
    monkeypatch.setattr(init_db, "engine", SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
    monkeypatch.setattr(
        init_db,
        "inspect",
        lambda _engine: ExistingSchemaInspector(("candidates", "education")),
    )
    monkeypatch.setattr(
        init_db.Base.metadata,
        "create_all",
        lambda **_kwargs: pytest.fail("create_all must not run against an existing PostgreSQL schema"),
    )

    with pytest.raises(RuntimeError, match=r"candidates\.education"):
        init_db._prepare_schema()


def test_sqlite_adds_screening_details_without_losing_existing_results(monkeypatch):
    legacy_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    monkeypatch.setattr(init_db, "engine", legacy_engine)
    with legacy_engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE screening_results (
                id INTEGER PRIMARY KEY,
                application_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                matched_skills TEXT NOT NULL DEFAULT '[]',
                missing_skills TEXT NOT NULL DEFAULT '[]',
                explanation TEXT NOT NULL DEFAULT '',
                experience_summary TEXT NOT NULL DEFAULT '',
                recommendation VARCHAR(80) NOT NULL DEFAULT 'Review',
                created_at DATETIME NOT NULL
            )
            """
        )
        connection.execute(
            text(
                """
                INSERT INTO screening_results
                    (id, application_id, score, matched_skills, missing_skills, explanation, created_at)
                VALUES (1, 1, 72, '["Python"]', '[]', 'Existing screening record', '2026-01-01 00:00:00')
                """
            )
        )

    try:
        init_db.initialize_database()
        inspector = inspect(legacy_engine)
        columns = {column["name"] for column in inspector.get_columns("screening_results")}
        assert {
            "resume_summary",
            "education_summary",
            "score_breakdown",
            "input_fingerprint",
        }.issubset(columns)
        with legacy_engine.connect() as connection:
            result = connection.execute(
                text("SELECT score, explanation, score_breakdown FROM screening_results WHERE id = 1")
            ).mappings().one()
        assert result["score"] == 72
        assert result["explanation"] == "Existing screening record"
        assert result["score_breakdown"] == "{}"
    finally:
        legacy_engine.dispose()
