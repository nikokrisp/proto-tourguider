"""Keep all API tests isolated from the developer's local feedback database."""
import os
import tempfile
from pathlib import Path

import pytest

_test_data = tempfile.TemporaryDirectory(prefix="tourguider-tests-")
os.environ["TOURGUIDER_DB"] = str(Path(_test_data.name) / "feedback.db")


@pytest.fixture(autouse=True)
def clear_feedback_database():
    from backend import feedback

    feedback.reset()
    yield
    feedback.reset()
