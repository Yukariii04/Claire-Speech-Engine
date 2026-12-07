# The Claire Speech Engine API

```python
from cse import SpeechEngine

engine = SpeechEngine()
engine.load_backend("cam")
engine.load_voice("cam-speaker_0-default")
speech = engine.speak(
    "Hello from The Claire Speech Engine."
)
print(speech.audio_path)
```

## Overview

The Claire Speech Engine (CSE) provides a simple, robust public API for speech synthesis. Orchestration, CPE reasoning, and native CAM ONNX inference sit behind the `SpeechEngine` class.

## Installation

```bash
pip install claire-speech-engine
```

Or install from source for local development:

```bash
git clone https://github.com/Yukariii04/Claire-Speech-Engine.git
cd Claire-Speech-Engine
pip install -e ".[dev]"
```

## Quick Start

1. Initialize the engine and select native `cam`.
2. Load a voice (or call `engine.load_voice()` to use your saved preference).
3. Call `speak()`.

```python
from cse import SpeechEngine

engine = SpeechEngine()
engine.load_backend("cam")
engine.load_voice("cam-speaker_0-default")
result = engine.speak("Welcome to the public API.")

if result.success:
    print(f"Audio saved to: {result.audio_path}")
```

## Configuration

You can configure the engine during initialization using a dictionary, a file path, or an `EngineConfig` object.

```python
from cse import SpeechEngine
from cse.api.config import EngineConfig

engine = SpeechEngine({"runtime": {"debug": True}})
config = EngineConfig(overrides={"engine": {"name": "CSE Custom"}})
engine2 = SpeechEngine(config)
```

## Voice Loading

Voices are loaded by their CAM voice ID, speaker, or style (`"cam-speaker_0-default"`, `"cam-speaker_1-happy"`, `"happy"`, `"speaker_0"`). Calling `load_voice()` without arguments resolves your preferred voice from CLI configuration (`cse voice`), or picks `"cam-speaker_0-default"`.

```python
engine.load_backend("cam")

available_voices = engine.list_voices()
print(len(available_voices))

engine.load_voice("cam-speaker_0-happy")

current_voice = engine.get_voice()
if current_voice is not None:
    print(current_voice.metadata.name)
```

## Speech Generation

Calling `speak()` executes the generation pipeline: `Text -> PerformanceContext -> ReasoningPipeline -> PerformanceGraph -> VoiceRuntime -> CAMBackend -> WAV File`.

```python
result = engine.speak("Synthesis is now running natively on CAM.")
```

If speech generation fails, a `SpeechEngineError` is raised.

## Lifecycle

When finished, call `shutdown()` (idempotent) to release resources:

```python
engine = SpeechEngine()
engine.load_backend("cam")
engine.load_voice("cam-speaker_0-default")
engine.speak("Goodbye.")
engine.shutdown()
```

## Error Handling

The API exposes three typed exceptions:
- `SpeechEngineError`: Base exception for any generic API failure.
- `VoiceNotLoadedError`: Raised if you attempt to call `speak()` without loading a voice first.
- `ConfigurationError`: Raised if you pass an invalid configuration during initialization.
