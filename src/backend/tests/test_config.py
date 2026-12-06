"""Config root discovery works outside the repo checkout layout."""

from app import config as config_mod
from app.config import AppConfig


def test_docs_default_off_when_token_required():
    config = AppConfig(
        database_url="postgresql+psycopg://x",
        require_api_token=True,
        expose_docs=None,
    )
    assert config.docs_enabled() is False


def test_docs_default_on_for_local():
    config = AppConfig(
        database_url="postgresql+psycopg://x",
        require_api_token=False,
        expose_docs=None,
    )
    assert config.docs_enabled() is True


def test_docs_explicit_override():
    config = AppConfig(
        database_url="postgresql+psycopg://x",
        require_api_token=True,
        expose_docs=True,
    )
    assert config.docs_enabled() is True


def test_empty_ollama_base_url_and_model_use_defaults():
    """Compose injects blank OLLAMA_* when unset; keep Cloud defaults."""
    config = AppConfig(
        database_url="postgresql+psycopg://x",
        ollama_base_url="",
        ollama_model="  ",
    )
    assert config.ollama_base_url == "https://ollama.com/v1"
    assert config.ollama_model == "gemma4:31b"


def test_discover_root_docker_shallow_tree(tmp_path, monkeypatch):
    package = tmp_path / "app"
    package.mkdir()
    fake = package / "config.py"
    fake.write_text("# placeholder\n")
    monkeypatch.setattr(config_mod, "__file__", str(fake))
    assert config_mod._discover_root() == tmp_path


def test_discover_root_finds_compose_marker(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    package = root / "src" / "backend" / "app"
    package.mkdir(parents=True)
    (root / "docker-compose.yml").write_text("services: {}\n")
    fake = package / "config.py"
    fake.write_text("# placeholder\n")
    monkeypatch.setattr(config_mod, "__file__", str(fake))
    assert config_mod._discover_root() == root
