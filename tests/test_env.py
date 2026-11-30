"""Tests for studio.env.load_env (ported from the v1 pipeline's config.py)."""

from __future__ import annotations

import os

import pytest

from studio import env


@pytest.fixture(autouse=True)
def clean_environ(monkeypatch):
    """Keep the real environment untouched; tests set/restore their own vars."""
    for key in ("ENVTEST_A", "ENVTEST_B", "ENVTEST_C", "ENVTEST_D", "ENVTEST_E"):
        monkeypatch.delenv(key, raising=False)
    return monkeypatch


def test_missing_file_is_a_no_op(tmp_path):
    env.load_env(tmp_path / "does-not-exist.env")  # must not raise


def test_parses_quotes_export_and_comments(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "# a comment",
                "ENVTEST_A=1",
                'ENVTEST_B="two words"',
                "ENVTEST_C='single quoted'",
                "export ENVTEST_D=exported",
                "",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    env.load_env(env_file)
    assert os.environ["ENVTEST_A"] == "1"
    assert os.environ["ENVTEST_B"] == "two words"
    assert os.environ["ENVTEST_C"] == "single quoted"
    assert os.environ["ENVTEST_D"] == "exported"


def test_blank_values_skipped(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("ENVTEST_E=\nALSO_BLANK=\n", encoding="utf-8")
    env.load_env(env_file)
    assert "ENVTEST_E" not in os.environ


def test_existing_environment_wins(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("ENVTEST_A=from-file\n", encoding="utf-8")
    monkeypatch.setenv("ENVTEST_A", "from-shell")
    env.load_env(env_file)
    assert os.environ["ENVTEST_A"] == "from-shell"


def test_lines_without_equals_are_ignored(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("just some prose\nENVTEST_A=fine\n", encoding="utf-8")
    env.load_env(env_file)
    assert os.environ["ENVTEST_A"] == "fine"


def test_default_path_is_repo_root_dotenv(monkeypatch, tmp_path):
    """With no path argument, load_env reads ROOT/.env (which may not exist)."""
    dotenv = tmp_path / ".env"
    dotenv.write_text("ENVTEST_A=root-default\n", encoding="utf-8")
    monkeypatch.setattr("studio.paths.ROOT", tmp_path)
    env.load_env()
    assert os.environ["ENVTEST_A"] == "root-default"
