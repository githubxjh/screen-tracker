import shutil
import uuid
from pathlib import Path

import pytest


TESTS_TMP_ROOT = Path(__file__).parent / "_tmp_pytest"


@pytest.fixture
def workspace_tmpdir():
    TESTS_TMP_ROOT.mkdir(parents=True, exist_ok=True)
    temp_dir = TESTS_TMP_ROOT / uuid.uuid4().hex
    temp_dir.mkdir(parents=True, exist_ok=False)
    try:
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def tmp_path(workspace_tmpdir):
    return workspace_tmpdir
