"""Public Speech Engine API (PRD-009 §4, PRD-015 §10)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cse.runtime.voice.info import BackendVoiceInfo
from cse.voice import VoicePackage

from cse.api.config import EngineConfig
from cse.api.exceptions import (
    ConfigurationError,
    SpeechEngineError,
    VoiceNotLoadedError,
)
from cse.api.lifecycle import EngineState
from cse.runtime.voice.runtime import VoiceRuntime


class SpeechEngine:
    """The main entry point for The Claire Speech Engine."""

    def __init__(self, config: EngineConfig | dict | str | Path | None = None) -> None:
        """Initialize the SpeechEngine with an optional configuration."""
        self._config = self._resolve_config(config)
        self._runtime = VoiceRuntime()
        self._runtime.initialize()
        self._state = EngineState.READY
        self._voice_loaded = False

    def _resolve_config(self, config: Any) -> EngineConfig:
        """Resolve varying config input types into an EngineConfig."""
        if isinstance(config, EngineConfig):
            return config
        if isinstance(config, (str, Path)):
            return EngineConfig(config_path=Path(config))
        if isinstance(config, dict):
            return EngineConfig(overrides=config)
        if config is None:
            return EngineConfig()
        raise ConfigurationError("Invalid configuration type provided.")

    def load_voice(self, voice_id: str | None = None) -> bool:
        """Load a voice by ID.

        PRD-015 §10: If no voice_id provided, checks user config,
        then falls back to backend default.
        """
        self._check_state()

        if voice_id is None:
            # Check user config, falling back if a saved voice is stale for the active backend
            from cse.config.user_config import get_preference
            pref_voice = get_preference("voice")
            backend = self._runtime.get_backend()
            voices = backend.list_voices()
            if pref_voice and (not voices or backend.validate_voice(pref_voice)):
                voice_id = pref_voice
            else:
                voice_id = voices[0]["id"] if voices else (pref_voice or "default")

        try:
            self._runtime.load_voice(voice_id)
            self._voice_loaded = True
            return True
        except Exception as e:
            raise SpeechEngineError(f"Failed to load voice {voice_id}: {e}") from e

    def get_voice(self) -> VoicePackage | BackendVoiceInfo | None:
        """Get the currently loaded voice (VoicePackage or BackendVoiceInfo)."""
        self._check_state()
        return self._runtime.get_loaded_voice()

    def list_voices(self) -> list[dict[str, str]]:
        """List voices available for the current backend.

        PRD-015 §4: Returns structured metadata from the backend.
        """
        self._check_state()
        return self._runtime.get_backend().list_voices()

    def load_backend(self, backend_id: str) -> None:
        """Load an acoustic backend."""
        self._check_state()
        self._runtime.load_backend(backend_id)
        self._voice_loaded = False  # Reset voice state on backend switch

    def get_backend_capabilities(self) -> dict[str, Any]:
        """Get capabilities of the current backend."""
        self._check_state()
        caps = self._runtime.get_backend().get_capabilities()
        return caps.__dict__ if hasattr(caps, "__dict__") else {}

    def speak(self, text: str) -> Any:
        """Generate speech from text.
        
        Orchestrates: Text -> PerformanceContext -> ReasoningPipeline -> PerformanceGraph -> Runtime -> Backend -> Result.
        """
        self._check_state()
        if not self._voice_loaded:
            raise VoiceNotLoadedError("Cannot speak without loading a voice first.")
        
        try:
            from cse.performance.integration import generate_performance_graph
            
            graph = generate_performance_graph(text)
            return self._runtime.process(graph)
        except Exception as e:
            raise SpeechEngineError(f"Speech generation failed: {e}") from e

    def reload_config(self) -> None:
        """Reload the engine configuration."""
        self._check_state()

    @staticmethod
    def get_version() -> str:
        """Return the Claire Speech Engine version string."""
        return "1.0.5"

    def shutdown(self) -> None:
        """Safely shutdown the engine and release resources. Idempotent."""
        if self._state == EngineState.SHUTDOWN:
            return
        self._runtime.shutdown()
        self._voice_loaded = False
        self._state = EngineState.SHUTDOWN

    def _check_state(self) -> None:
        """Ensure the engine is ready to receive commands."""
        if self._state == EngineState.SHUTDOWN:
            raise SpeechEngineError("Engine is shut down.")
