"""
Tests for modules: config, errors, projects (export/import).
"""
import pytest
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.config import MAX_FILE_MB, MAX_ROWS, MAX_COLUMNS, MAX_FILE_BYTES
from modules.errors import user_message, validate_sql_single_statement, validate_url_basic
from modules.projects import load_user_projects, ProjectManager


def test_config_limits():
    assert MAX_FILE_MB >= 1
    assert MAX_ROWS >= 1000
    assert MAX_COLUMNS >= 10
    assert MAX_FILE_BYTES == MAX_FILE_MB * 1024 * 1024


def test_user_message():
    msg = user_message("file_too_large", max_mb=100)
    assert "100" in msg
    msg = user_message("generic")
    assert len(msg) > 0


def test_validate_sql_single():
    assert validate_sql_single_statement("SELECT * FROM t") is True
    assert validate_sql_single_statement("SELECT * FROM t;") is True
    assert validate_sql_single_statement("SELECT * FROM t; DELETE FROM t") is False
    assert validate_sql_single_statement("") is False


def test_validate_url():
    assert validate_url_basic("https://drive.google.com/file/d/abc") is True
    assert validate_url_basic("https://example.com") is True
    assert validate_url_basic("") is False
    assert validate_url_basic("  ") is False


@pytest.fixture
def temp_user():
    return "test_export_import@example.com"


def test_export_import_projects(temp_user, tmp_path):
    """Test project export and import (ProjectManager)."""
    import modules.projects as proj_mod
    orig_dir = proj_mod.PROJECTS_DIR
    proj_mod.PROJECTS_DIR = str(tmp_path)
    proj_mod.ensure_projects_dir()
    try:
        pm = ProjectManager(temp_user)
        pm.create("P1", {"rows": 10})
        pm.create("P2", {"rows": 20})
        exported = pm.export_all_as_json()
        data = json.loads(exported)
        assert "projects" in data
        assert len(data["projects"]) == 2
        ok, msg = pm.import_from_json(exported, merge=False)
        assert ok is True
        assert "2" in msg
        ok2, _ = pm.import_from_json(exported, merge=True)
        assert ok2 is True
        assert len(load_user_projects(temp_user)) >= 2
    finally:
        proj_mod.PROJECTS_DIR = orig_dir
