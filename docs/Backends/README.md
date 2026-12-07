# Acoustic Backend Architecture & Synthesis Layer

The Claire Speech Engine (CSE) coordinates text processing and communication reasoning via the Claire Performance Engine (CPE) to produce an immutable `PerformanceGraph`. Acoustic synthesis is executed natively and exclusively by **CAM (Claire Acoustic Model)** (`CAMBackend`), rendering the `PerformanceGraph` into 24 kHz speech waveforms via two-stage ONNX Runtime inference (`cam_acoustic*.onnx` + `cam_vocoder*.onnx`).

```text
CSE
 └── CPE
      └── PerformanceGraph (Contract)
           └── CAM (ONNX Runtime)
                └── 24 kHz Speech
```

A lightweight `dummy` backend (`DummyBackend`) remains strictly as an internal framework validation stub (`NotImplementedError` on `translate()`). No third-party TTS backends are bundled or supported.

## Supported Acoustic Implementations

| Backend | Status | Role |
|---|---|---|
| `cam` | Active (Native) | Native Claire Acoustic Model (`CAMBackend`, two-stage ONNX Runtime). Requires cached/local trained weights. |
| `dummy` | Internal Test Stub | Framework lifecycle/validation stub without audio models. |

## Runtime Backend Invocation

Invoke native CAM at runtime (requires ONNX weights in `~/.cache/claire/cam/v1.0.0`, `$CSE_CAM_CACHE_DIR`, or `CAMConfig` explicit paths):

```python
from cse import SpeechEngine

engine = SpeechEngine()
engine.load_backend("cam")
engine.load_voice("cam-speaker_0-default")
speech = engine.speak("Hello from native CAM.")
```

## Capability Reporting

Applications can query the loaded backend's capabilities at runtime:

```python
caps = engine.get_backend_capabilities()
print(caps["backend_name"])        # "cam"
print(caps["supports_streaming"])  # False
print(caps["emotion"])             # "high"
print(caps["sample_rate"])         # 24000
```

## Implementing the Backend Contract

All acoustic implementations adhere to `cse.acoustic.backend.interface.AcousticBackend`:
1. Inherit from `cse.acoustic.backend.interface.AcousticBackend`.
2. Implement `initialize()`, `shutdown()`, `translate()`, `get_capabilities()`, and `validate_graph()`.
3. Return `BackendCapabilities` and immutable `SpeechResult` objects.

## Evaluation Utilities

Run standard synthesis evaluation across prompts:

```bash
python evaluation/compare.py
```

This runs prompts (`evaluation/prompts/standard.txt`) through registered validation/CAM backends and stores logs/outputs under `evaluation/outputs/<backend>/`.
