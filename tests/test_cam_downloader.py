"""Tests for CAM Model Downloader and Cache Manager (PRD-028 §5, §23)."""

import os
from pathlib import Path
import pytest

from unittest.mock import patch

from cse.acoustic.cam.downloader import (
    CAM_DEFAULT_REPO_ID,
    CAM_VERSION_PIN,
    get_cam_cache_dir,
    get_cam_repo_id,
    get_cam_revision,
    resolve_cam_model_paths,
)


class TestCAMDownloader:
    def test_cache_dir_created(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CSE_CAM_CACHE_DIR", str(tmp_path / "cache_cam"))
        cache_dir = get_cam_cache_dir()
        assert cache_dir.exists()
        assert cache_dir == tmp_path / "cache_cam"

    def test_resolve_cam_model_paths_absent_fails_explicitly_without_fabrication(self, tmp_path, monkeypatch):
        cache_dir = tmp_path / "test_models"
        monkeypatch.setenv("CSE_CAM_CACHE_DIR", str(cache_dir))
        
        # Must fail explicitly with FileNotFoundError
        with pytest.raises(FileNotFoundError) as exc_info:
            resolve_cam_model_paths(quantized=True)
        assert "Trained CAM model artifacts not found" in str(exc_info.value)
        assert "Silent fabrication of randomly initialized weights is strictly prohibited" in str(exc_info.value)
        
        # Proves no random ONNX artifacts were created
        created_onnx = list(cache_dir.glob("*.onnx"))
        assert len(created_onnx) == 0

    def test_resolve_cam_model_paths_resolves_when_present(self, tmp_path, monkeypatch):
        cache_dir = tmp_path / "test_models"
        cache_dir.mkdir(parents=True, exist_ok=True)
        monkeypatch.setenv("CSE_CAM_CACHE_DIR", str(cache_dir))

        # Place mock model files
        ac_mock = cache_dir / "cam_acoustic_int8.onnx"
        voc_mock = cache_dir / "cam_vocoder_int8.onnx"
        ac_mock.write_bytes(b"mock_acoustic")
        voc_mock.write_bytes(b"mock_vocoder")

        ac_path, voc_path = resolve_cam_model_paths(quantized=True)
        assert ac_path == ac_mock
        assert voc_path == voc_mock

    def test_custom_repo_id_and_revision_env_overrides(self, tmp_path, monkeypatch):
        monkeypatch.setenv("CSE_CAM_CACHE_DIR", str(tmp_path / "cache_custom"))
        monkeypatch.setenv("CSE_CAM_REPO_ID", "Yukariii04/cam-001-expresso-read")
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            repo = get_cam_repo_id()
            rev = get_cam_revision(resolved_repo_id=repo)
            assert repo == "Yukariii04/cam-001-expresso-read"
            assert rev == "main"

        monkeypatch.setenv("CSE_CAM_REVISION", "v1.0.5")
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            assert get_cam_revision(resolved_repo_id=repo) == "v1.0.5"

        monkeypatch.delenv("CSE_CAM_REPO_ID")
        monkeypatch.delenv("CSE_CAM_REVISION")
        with patch("cse.config.user_config._config_dir", return_value=tmp_path):
            assert get_cam_repo_id() == CAM_DEFAULT_REPO_ID
            assert get_cam_revision(resolved_repo_id=CAM_DEFAULT_REPO_ID) == CAM_VERSION_PIN

    def test_resolve_passes_custom_repo_and_revision_to_hf_download(self, tmp_path, monkeypatch):
        cache_dir = tmp_path / "hf_cache"
        monkeypatch.setenv("CSE_CAM_CACHE_DIR", str(cache_dir))

        def _fake_download(*, repo_id, filename, local_dir, revision):
            p = Path(local_dir) / filename
            p.write_bytes(f"{repo_id}@{revision}".encode())
            return str(p)

        with patch("huggingface_hub.hf_hub_download", side_effect=_fake_download) as mock_dl:
            ac, voc = resolve_cam_model_paths(
                quantized=True,
                repo_id="Yukariii04/cam-001-test",
                revision="main",
            )
            assert ac.is_file() and voc.is_file()
            assert mock_dl.call_count == 2
            assert mock_dl.call_args_list[0].kwargs["repo_id"] == "Yukariii04/cam-001-test"
            assert mock_dl.call_args_list[0].kwargs["revision"] == "main"
