# The Claire Speech Engine (CSE)

**The Claire Speech Engine** is a production-grade, native speech synthesis library built in Python around the **Claire Acoustic Model (CAM)**.

## Installation

```bash
pip install claire-speech-engine
```

To install from source with all development, export, and training dependencies (**Python 3.10 – 3.12**):

```bash
git clone https://github.com/Yukariii04/Claire-Speech-Engine.git
cd Claire-Speech-Engine
pip install -r requirements.txt
```

Or install lightweight runtime + test tools only via `pip install -e ".[dev]"`.

For CUDA GPU ONNX inference or CAM training, install CUDA PyTorch and `onnxruntime-gpu` first, then run `pip install --no-deps -e .` so CPU `onnxruntime` does not overwrite `onnxruntime-gpu`:

```bash
pip install --no-deps -e .
```

## Quick Start

### 1. Setup Native CAM Weights & Environment
CSE synthesizes speech natively through **CAM** (`CAMBackend`) using two-stage ONNX Runtime inference (`cam_acoustic_int8.onnx` + `cam_vocoder_int8.onnx`, or FP32 equivalents). Model weights are resolved from `$CSE_CAM_CACHE_DIR`, `~/.cache/claire/cam/v1.0.0`, or configured paths:

```bash
# Verify CAM dependencies, eSpeak-ng phonemization, and download ONNX weights
cse setup
```

### 2. Examples
Scaffold a runnable native CAM example into your current directory:

```bash
cse example
python example_cam.py
```

### 3. CLI
```bash
# List available CAM model profiles (INT8 / FP32) and local cache status
cse models

# Interactively select your default model precision profile
cse model

# Interactively select your default CAM speaker/style voice
cse voice
```

### 4. Python API

```python
from cse import SpeechEngine

engine = SpeechEngine()
engine.load_backend("cam")
# Loads your saved CLI preference, or falls back to 'cam-speaker_0-default'
engine.load_voice()

speech = engine.speak("Synthesis runs natively on the Claire Acoustic Model.")
if speech.success:
    print(f"Audio saved to: {speech.audio_path}")

engine.shutdown()
```

## Architecture & Vision

Read these documents to understand the core philosophy and design of the engine:
- [Project Vision Document (PVD-001)](docs/PVDs/PVD-001.md)
- [Architecture Overview](docs/Architecture/ARCHITECTURE.md)
- [Acoustic Backend Architecture](docs/Backends/README.md)

## System Overview & Roadmap

The Claire Speech Engine (CSE) is at **v1.0.5** with an end-to-end native CAM pipeline:
1. **CSE (Complete Engine & Orchestration)**: Runtime lifecycle, streaming transport, voice registries, CLI tools, and packaging.
2. **CPE (Claire Performance Engine)**: Deterministic communication and performance reasoning passes (`meaning` -> `intent` -> `planning`) producing the immutable `PerformanceGraph`.
3. **CAM (Claire Acoustic Model)**: Native FastSpeech2-style Conformer acoustic model + neural vocoder executing via two-stage ONNX Runtime (`24 kHz`, 100-mel, 4 speakers × 8 Expresso READ styles).

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

## Development

### Running Tests
```bash
pytest tests/
```

### Running Golden Tests
```bash
pytest tests/golden/test_perf_golden.py
```
*See [docs/Benchmarks/README.md](docs/Benchmarks/README.md) for full performance targets and reports.*
