"""Tests for the Native CAM CLI (PRD-010, PRD-015)."""

import argparse
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest

from cse.cli.commands import command_model, command_models, command_setup, command_version, command_voice
from cse.cli.parser import create_parser


def test_parser_creation():
    parser = create_parser()
    assert parser.prog == "cse"


def test_help_command():
    result = subprocess.run([sys.executable, "-m", "cse.cli.main", "help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "models" in result.stdout
    assert "model" in result.stdout
    assert "voice" in result.stdout
    assert "kittentts" not in result.stdout.lower()
    assert "voices" not in result.stdout.split()
    assert "backends" not in result.stdout.split()


def test_help_flag():
    result = subprocess.run([sys.executable, "-m", "cse.cli.main", "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "models" in result.stdout
    assert "model" in result.stdout
    assert "voice" in result.stdout
    assert "voices" not in result.stdout.split()
    assert "backends" not in result.stdout.split()


def test_version_command():
    result = subprocess.run([sys.executable, "-m", "cse.cli.main", "version"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "Claire Speech Engine 1.0.5" in result.stdout


def test_voices_command_is_rejected():
    """Verify that 'cse voices' is no longer a valid top-level command."""
    result = subprocess.run([sys.executable, "-m", "cse.cli.main", "voices"], capture_output=True, text=True)
    assert result.returncode != 0
    assert "invalid choice: 'voices'" in result.stderr or "invalid choice: 'voices'" in result.stdout


def test_backends_command_is_rejected():
    """Verify that 'cse backends' is no longer a valid top-level command."""
    result = subprocess.run([sys.executable, "-m", "cse.cli.main", "backends"], capture_output=True, text=True)
    assert result.returncode != 0
    assert "invalid choice: 'backends'" in result.stderr or "invalid choice: 'backends'" in result.stdout


def test_models_command():
    result = subprocess.run([sys.executable, "-m", "cse.cli.main", "models"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "cam-001-int8" in result.stdout
    assert "cam-001-fp32" in result.stdout
    assert "kittentts" not in result.stdout.lower()


class TestCLIModelCommands:
    def test_parser_has_models_and_model_commands(self):
        parser = create_parser()
        args = parser.parse_args(["models"])
        assert args.command == "models"

        args = parser.parse_args(["model", "current"])
        assert args.command == "model"
        assert args.model_command == "current"

    def test_parser_model_set(self):
        parser = create_parser()
        args = parser.parse_args(["model", "set", "cam-001-fp32"])
        assert args.command == "model"
        assert args.model_command == "set"
        assert args.model_id == "cam-001-fp32"

    def test_parser_model_reset(self):
        parser = create_parser()
        args = parser.parse_args(["model", "reset"])
        assert args.model_command == "reset"

    def test_command_model_current_no_prefs(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            args = argparse.Namespace(model_command="current")
            assert command_model(args) == 0

    def test_command_model_set_valid(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            args = argparse.Namespace(model_command="set", model_id="cam-001-fp32")
            assert command_model(args) == 0

            from cse.config.user_config import get_preference
            assert get_preference("model") == "cam-001-fp32"

    def test_command_model_set_invalid(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            args = argparse.Namespace(model_command="set", model_id="invalid-bogus-model")
            assert command_model(args) == 1

    def test_command_model_reset(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.config.user_config import get_preference, set_preference
            set_preference("model", "cam-001-fp32")
            args = argparse.Namespace(model_command="reset")
            assert command_model(args) == 0
            assert get_preference("model") == "cam-001-int8"


class TestCLIVoiceDirectSelection:
    def test_command_voice_set_style_shorthand(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            args = argparse.Namespace(voice_command="set", voice="happy")
            assert command_voice(args) == 0

            from cse.config.user_config import get_preference
            assert get_preference("backend") == "cam"
            assert get_preference("voice") == "happy"

    def test_command_voice_set_voice_id(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            args = argparse.Namespace(voice_command="set", voice="cam-speaker_2-enunciated")
            assert command_voice(args) == 0

            from cse.config.user_config import get_preference
            assert get_preference("voice") == "cam-speaker_2-enunciated"

    def test_command_voice_set_invalid(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            args = argparse.Namespace(voice_command="set", voice="nonexistent_voice")
            assert command_voice(args) == 1

    def test_command_voice_current(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            args = argparse.Namespace(voice_command="current")
            assert command_voice(args) == 0

    def test_command_voice_reset(self, tmp_path):
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            from cse.config.user_config import get_preference, set_preference
            set_preference("voice", "cam-speaker_3-whisper")
            args = argparse.Namespace(voice_command="reset")
            assert command_voice(args) == 0
            assert get_preference("voice") == "cam-speaker_0-default"


class TestCLISetupCommand:
    def test_parser_setup_has_no_backend_arg(self):
        parser = create_parser()
        args = parser.parse_args(["setup"])
        assert args.command == "setup"
        with pytest.raises(SystemExit):
            parser.parse_args(["setup", "cam"])

    def test_setup_help_does_not_expose_backend(self):
        result = subprocess.run([sys.executable, "-m", "cse.cli.main", "setup", "--help"], capture_output=True, text=True)
        assert result.returncode == 0
        assert "backend_name" not in result.stdout
        assert "kittentts" not in result.stdout.lower()

    def test_command_setup_success(self, tmp_path):
        from cse.config.user_config import get_preference

        fake_ac = tmp_path / "cam_acoustic_int8.onnx"
        fake_voc = tmp_path / "cam_vocoder_int8.onnx"
        with patch("cse.cli.commands._verify_cam_runtime", return_value={"missing": [], "espeak_ok": True}), \
             patch("cse.acoustic.cam.downloader.resolve_cam_model_paths", return_value=(fake_ac, fake_voc)) as mock_resolve, \
             patch("cse.config.user_config._config_dir", return_value=tmp_path):
            assert command_setup(argparse.Namespace()) == 0
            mock_resolve.assert_called_once_with(quantized=True)
            assert get_preference("backend") == "cam"
            assert get_preference("model") == "cam-001-int8"
            assert get_preference("voice") == "cam-speaker_0-default"

    def test_command_setup_heals_stale_legacy_preferences(self, tmp_path):
        from cse.config.user_config import get_preference, set_preference

        fake_ac = tmp_path / "cam_acoustic_int8.onnx"
        fake_voc = tmp_path / "cam_vocoder_int8.onnx"
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            set_preference("voice", "expr-voice-5-f")
            set_preference("model", "unknown-legacy-model")
            with patch("cse.cli.commands._verify_cam_runtime", return_value={"missing": [], "espeak_ok": True}), \
                 patch("cse.acoustic.cam.downloader.resolve_cam_model_paths", return_value=(fake_ac, fake_voc)) as mock_resolve:
                assert command_setup(argparse.Namespace()) == 0
                mock_resolve.assert_called_once_with(quantized=True)
                assert get_preference("model") == "cam-001-int8"
                assert get_preference("voice") == "cam-speaker_0-default"

    def test_command_setup_missing_dependency_install_failure(self, tmp_path):
        from unittest.mock import MagicMock

        mock_proc = MagicMock()
        mock_proc.returncode = 1
        with patch("cse.cli.commands._verify_cam_runtime", return_value={"missing": ["onnxruntime"], "espeak_ok": False}), \
             patch("subprocess.run", return_value=mock_proc) as mock_sub, \
             patch("cse.acoustic.cam.downloader.resolve_cam_model_paths") as mock_resolve, \
             patch("cse.config.user_config._config_dir", return_value=tmp_path):
            assert command_setup(argparse.Namespace()) == 1
            mock_sub.assert_called_once()
            mock_resolve.assert_not_called()

    def test_command_setup_espeak_failure_fails(self, tmp_path):
        with patch("cse.cli.commands._verify_cam_runtime", return_value={"missing": [], "espeak_ok": False}), \
             patch("cse.acoustic.cam.downloader.resolve_cam_model_paths") as mock_resolve, \
             patch("cse.config.user_config._config_dir", return_value=tmp_path):
            assert command_setup(argparse.Namespace()) == 1
            mock_resolve.assert_not_called()

    def test_command_setup_model_resolution_error(self, tmp_path):
        with patch("cse.cli.commands._verify_cam_runtime", return_value={"missing": [], "espeak_ok": True}), \
             patch("cse.acoustic.cam.downloader.resolve_cam_model_paths", side_effect=FileNotFoundError("Weights not cached")), \
             patch("cse.config.user_config._config_dir", return_value=tmp_path):
            assert command_setup(argparse.Namespace()) == 1
