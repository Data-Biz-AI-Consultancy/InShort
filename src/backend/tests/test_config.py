"""Config root discovery works outside the repo checkout layout."""

from app import config as config_mod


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
