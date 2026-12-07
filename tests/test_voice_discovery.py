"""Tests for Native CAM Voice Discovery, Validation & Selection (PRD-015, PRD-028)."""

from __future__ import annotations

import argparse
from unittest.mock import patch

import pytest

from cse.acoustic.backend.exceptions import BackendNotFoundError
from cse.acoustic.cam.config import EXPRESSO_READ_STYLES, EXPRESSO_SPEAKERS


class TestCAMVoiceDiscovery:
    def test_list_voices_returns_expresso_read_matrix(self):
        from cse.acoustic.cam.backend import CAMBackend
        backend = CAMBackend()
        voices = backend.list_voices()
        assert isinstance(voices, list)
        assert len(voices) == len(EXPRESSO_SPEAKERS) * len(EXPRESSO_READ_STYLES)

    def test_list_voices_has_required_keys(self):
        from cse.acoustic.cam.backend import CAMBackend
        backend = CAMBackend()
        for v in backend.list_voices():
            assert "id" in v
            assert "name" in v
            assert "language" in v
            assert "gender" in v
            assert "speaker" in v
            assert "style" in v

    def test_validate_voice_known(self):
        from cse.acoustic.cam.backend import CAMBackend
        backend = CAMBackend()
        assert backend.validate_voice("cam-speaker_0-default") is True
        assert backend.validate_voice("cam-speaker_3-whisper") is True

    def test_validate_voice_unknown(self):
        from cse.acoustic.cam.backend import CAMBackend
        backend = CAMBackend()
        assert backend.validate_voice("nonexistent_voice_xyz") is False

    def test_validate_voice_speaker_and_style_shorthands(self):
        from cse.acoustic.cam.backend import CAMBackend
        backend = CAMBackend()
        assert backend.validate_voice("happy") is True
        assert backend.validate_voice("narration") is True
        assert backend.validate_voice("speaker_0") is True

    def test_default_voice_in_list(self):
        from cse.acoustic.cam.backend import CAMBackend
        backend = CAMBackend()
        ids = [v["id"] for v in backend.list_voices()]
        assert "cam-speaker_0-default" in ids


class TestInterfaceDefaults:
    def test_base_list_voices_empty(self):
        from cse.acoustic.backend.dummy_backend import DummyBackend
        backend = DummyBackend()
        assert backend.list_voices() == []

    def test_base_validate_voice_accepts_anything_when_no_voices(self):
        from cse.acoustic.backend.dummy_backend import DummyBackend
        backend = DummyBackend()
        assert backend.validate_voice("literally_anything") is True


class TestUserConfig:
    def test_load_config_missing_file(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.config.user_config import load_config
            assert load_config() == {}

    def test_save_and_load_config(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.config.user_config import load_config, save_config
            save_config({"backend": "cam", "voice": "cam-speaker_0-default"})
            cfg = load_config()
            assert cfg["backend"] == "cam"
            assert cfg["voice"] == "cam-speaker_0-default"

    def test_set_and_get_preference(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.config.user_config import get_preference, set_preference
            set_preference("backend", "cam")
            assert get_preference("backend") == "cam"

    def test_clear_preferences(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.config.user_config import clear_preferences, load_config, set_preference
            set_preference("backend", "cam")
            clear_preferences()
            assert load_config() == {}

    def test_get_preference_missing_key(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.config.user_config import get_preference
            assert get_preference("nonexistent") is None


class TestVoiceRuntimeVoiceManagement:
    def test_load_voice_cam_native(self):
        from cse.runtime.voice.runtime import VoiceRuntime
        runtime = VoiceRuntime()
        runtime.initialize()
        runtime.load_backend("cam")
        runtime.load_voice("cam-speaker_0-default")
        runtime.shutdown()

    def test_load_voice_invalid_raises(self):
        from cse.runtime.voice.exceptions import VoiceNotFoundError
        from cse.runtime.voice.runtime import VoiceRuntime
        runtime = VoiceRuntime()
        runtime.initialize()
        runtime.load_backend("cam")
        with pytest.raises(VoiceNotFoundError, match="not available"):
            runtime.load_voice("completely_bogus_voice")
        runtime.shutdown()

    def test_get_backend_id(self):
        from cse.runtime.voice.runtime import VoiceRuntime
        runtime = VoiceRuntime()
        runtime.initialize()
        assert runtime.get_backend_id() == "dummy"
        runtime.load_backend("cam")
        assert runtime.get_backend_id() == "cam"
        runtime.shutdown()

    def test_available_backend_ids_is_cam_only(self):
        from cse.runtime.voice.runtime import VoiceRuntime
        ids = VoiceRuntime.available_backend_ids()
        assert ids == ["cam"]

    def test_removed_third_party_backend_rejected(self):
        from cse.runtime.voice.runtime import VoiceRuntime
        runtime = VoiceRuntime()
        runtime.initialize()
        with pytest.raises(BackendNotFoundError):
            runtime.load_backend("kittentts")
        runtime.shutdown()


class TestSpeechEngineVoiceManagement:
    def test_list_voices_returns_backend_voices(self):
        from cse import SpeechEngine
        engine = SpeechEngine()
        engine.load_backend("cam")
        voices = engine.list_voices()
        assert isinstance(voices, list)
        assert len(voices) == len(EXPRESSO_SPEAKERS) * len(EXPRESSO_READ_STYLES)
        assert all("id" in v for v in voices)
        engine.shutdown()

    def test_load_voice_no_args_uses_default(self):
        from cse import SpeechEngine
        engine = SpeechEngine()
        engine.load_backend("cam")
        with patch("cse.config.user_config.get_preference", return_value=None):
            engine.load_voice()
        engine.shutdown()

    def test_version_bumped(self):
        from cse import SpeechEngine
        engine = SpeechEngine()
        assert engine.get_version() == "1.0.5"
        engine.shutdown()

    def test_backend_switch_resets_voice(self):
        from cse import SpeechEngine
        engine = SpeechEngine()
        engine.load_backend("cam")
        engine.load_voice("cam-speaker_0-default")
        engine.load_backend("dummy")
        with pytest.raises(Exception):
            engine.speak("test")
        engine.shutdown()


class TestCLIVoiceCommands:
    def test_parser_has_voice_command(self):
        from cse.cli.parser import create_parser
        parser = create_parser()
        args = parser.parse_args(["voice", "current"])
        assert args.command == "voice"
        assert args.voice_command == "current"

    def test_parser_voice_set(self):
        from cse.cli.parser import create_parser
        parser = create_parser()
        args = parser.parse_args(["voice", "set", "cam-speaker_0-happy"])
        assert args.command == "voice"
        assert args.voice_command == "set"
        assert args.voice == "cam-speaker_0-happy"

    def test_parser_voice_reset(self):
        from cse.cli.parser import create_parser
        parser = create_parser()
        args = parser.parse_args(["voice", "reset"])
        assert args.voice_command == "reset"

    def test_command_voice_current_no_prefs(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.cli.commands import command_voice
            args = argparse.Namespace(voice_command="current")
            assert command_voice(args) == 0

    def test_command_voice_set_valid(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.cli.commands import command_voice
            from cse.config.user_config import get_preference
            args = argparse.Namespace(voice_command="set", voice="cam-speaker_0-happy")
            assert command_voice(args) == 0
            assert get_preference("voice") == "cam-speaker_0-happy"

    def test_command_voice_set_invalid_voice(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.cli.commands import command_voice
            args = argparse.Namespace(voice_command="set", voice="bogus_voice")
            assert command_voice(args) == 1

    def test_command_voice_reset(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.cli.commands import command_voice
            from cse.config.user_config import get_preference, set_preference
            set_preference("voice", "cam-speaker_2-sad")
            args = argparse.Namespace(voice_command="reset")
            assert command_voice(args) == 0
            assert get_preference("voice") == "cam-speaker_0-default"
