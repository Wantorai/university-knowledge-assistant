from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

from app.core.config import Settings


def test_database_url_uses_local_postgres_settings() -> None:
    settings = Settings(
        _env_file=None,
        POSTGRES_DB="assistant_test",
        POSTGRES_USER="assistant_user",
        POSTGRES_PASSWORD="test-password",
        POSTGRES_PORT=5433,
    )

    url = settings.DATABASE_URL

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "localhost"
    assert url.port == 5433
    assert url.database == "assistant_test"
    assert url.username == "assistant_user"
    assert url.password == "test-password"


def test_database_url_handles_special_characters_in_password() -> None:
    password = "p@ss:/?#% word"
    settings = Settings(_env_file=None, POSTGRES_PASSWORD=password)

    url = settings.DATABASE_URL

    assert url.password == password
    assert password not in str(url)


def test_alembic_configuration_loads_without_connecting_to_database() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    config = Config(str(backend_dir / "alembic.ini"))

    script_directory = ScriptDirectory.from_config(config)

    assert Path(script_directory.dir).resolve() == (backend_dir / "migrations").resolve()
    assert config.get_main_option("sqlalchemy.url") is None
