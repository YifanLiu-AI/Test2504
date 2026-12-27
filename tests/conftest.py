"""Keep v3 database, text log and report tests separate from the reader's files."""

import pytest


@pytest.fixture(autouse=True)
def isolated_log_directory(tmp_path, monkeypatch):
    """Legacy paths are relative to the working directory, including in reports."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("emotisense.config.load_dotenv", lambda: False)
