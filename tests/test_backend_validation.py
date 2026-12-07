"""Tests for backend validation (PRD-013, Native CAM only)."""

import pytest

from cse import SpeechEngine
from cse.acoustic.backend.exceptions import BackendNotFoundError


def test_backend_switching():
    """Verify backend switching between internal dummy stub and native CAM."""
    engine = SpeechEngine()

    caps1 = engine.get_backend_capabilities()
    assert caps1["backend_name"] == "dummy"

    engine.load_backend("cam")
    caps2 = engine.get_backend_capabilities()
    assert caps2["backend_name"] == "cam"
    assert caps2["sample_rate"] == 24000
    assert "emotion" in caps2

    engine.load_backend("dummy")
    caps3 = engine.get_backend_capabilities()
    assert caps3["backend_name"] == "dummy"

    engine.shutdown()


def test_invalid_and_removed_backends_rejected():
    """Verify invalid and excised third-party backends raise BackendNotFoundError."""
    engine = SpeechEngine()
    for removed in ("nonexistent", "kittentts"):
        with pytest.raises(BackendNotFoundError):
            engine.load_backend(removed)
    engine.shutdown()


def test_capability_reporting():
    """Verify capability structure."""
    engine = SpeechEngine()
    caps = engine.get_backend_capabilities()

    assert "backend_name" in caps
    assert "supports_streaming" in caps
    assert "emotion" in caps
    assert "sample_rate" in caps
    engine.shutdown()
