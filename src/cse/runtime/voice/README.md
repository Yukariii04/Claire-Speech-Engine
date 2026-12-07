# Voice Runtime

## Purpose

The **Voice Runtime** acts as the central orchestrator for the speech pipeline. It does **not** synthesize audio or load ML models itself. Instead, it provides a stable boundary that:
1. Receives a structured `PerformanceGraph` from the CPE reasoning pipeline.
2. Manages the currently loaded voice ID and runtime configuration.
3. Routes the `PerformanceGraph` to the native CAM acoustic synthesis layer (`cam`).
4. Manages strict state transitions to prevent pipeline errors.

## Runtime State Machine

The `VoiceRuntime` enforces the following states (`RuntimeState`):
- `UNINITIALIZED`: The runtime is instantiated but hasn't initialized the backend.
- `READY`: Backend initialized, awaiting a voice to be loaded.
- `VOICE_LOADED`: A voice is active and the runtime is ready to process performance graphs.
- `PROCESSING`: The runtime is currently passing a graph to the backend for synthesis.
- `SHUTDOWN`: The runtime has safely unloaded voices and shut down the backend.

## Voice Loading

Voice loading validates the voice ID directly against `CAMBackend` when `"cam"` is loaded (`cam-speaker_0-default`, speaker shorthands, or 8 Expresso READ style shorthands) and stores a `BackendVoiceInfo` object (`metadata.license` is `None`). For internal tests using `DummyBackend`, it resolves a registered `VoicePackage` from the package registry.

## Backend Interface & Plumbing

The `AcousticBackend` is the contract through which `CAMBackend` consumes the `PerformanceGraph`.

**Dummy Backend**
A default `DummyBackend` is used by `VoiceRuntime` at construction so tests and cold-start checks stay dependency-free until `load_backend("cam")` is invoked. It raises `NotImplementedError` if `translate()` is called.

## Public API

```python
from cse.runtime.voice import VoiceRuntime
from cse.performance.graph import PerformanceGraph

runtime = VoiceRuntime()
runtime.initialize()
runtime.load_backend("cam")
runtime.load_voice("cam-speaker_0-default")

graph = PerformanceGraph(
    text="Hello world.",
    character_state=None,
    semantics={},
    intent={},
    plan={},
)
result = runtime.process(graph)
runtime.shutdown()
```

## Features & Constraints

- **Runtime Plumbing**: `runtime.load_backend("cam")` activates native CAM synthesis (`VoiceRuntime.available_backend_ids() == ["cam"]`).
- **Single Active Voice**: The runtime manages one active voice at a time for synthesis dispatch.
- **State Validation**: Strict state guards prevent processing before initialization and voice loading.
