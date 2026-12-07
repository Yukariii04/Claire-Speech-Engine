"""CLI Commands implementation for Native CAM (PRD-010, PRD-015 §4-8)."""

from __future__ import annotations

import argparse
from typing import Any


CAM_MODELS: list[dict[str, str]] = [
    {
        "id": "cam-001-int8",
        "name": "CAM-001 Expresso READ (INT8)",
        "size": "~40 MB (INT8)",
        "precision": "INT8",
        "quantized": "true",
    },
    {
        "id": "cam-001-fp32",
        "name": "CAM-001 Expresso READ (FP32)",
        "size": "~104 MB (FP32)",
        "precision": "FP32",
        "quantized": "false",
    },
]

DEFAULT_CAM_MODEL = "cam-001-int8"
DEFAULT_CAM_VOICE = "cam-speaker_0-default"


def list_cam_models() -> list[dict[str, str]]:
    """Return available native CAM model profiles."""
    return list(CAM_MODELS)


def validate_cam_model(model_id: str) -> bool:
    """Check whether a CAM model profile identifier is valid."""
    normalized = model_id.strip().lower()
    return any(m["id"] == normalized for m in CAM_MODELS)


def command_version(args: argparse.Namespace) -> int:
    """Handle 'cse version' command."""
    from cse import SpeechEngine
    engine = SpeechEngine()
    print(f"Claire Speech Engine {engine.get_version()}")
    engine.shutdown()
    return 0


def command_models(args: argparse.Namespace) -> int:
    """Handle 'cse models' — list available native CAM model profiles and cache status."""
    from cse.acoustic.cam.downloader import get_cam_cache_dir
    from cse.config.user_config import get_preference

    active_model = get_preference("model") or DEFAULT_CAM_MODEL
    cache_dir = get_cam_cache_dir()

    print(f"\nNative CAM-001 Model Profiles (cache: {cache_dir})\n")
    print(f"  {'ID':<20} {'Name':<32} {'Size':<18} {'Cache':<14} {'Status'}")
    print(f"  {'-' * 20} {'-' * 32} {'-' * 18} {'-' * 14} {'-' * 10}")

    for m in CAM_MODELS:
        quantized = m["quantized"] == "true"
        ac_name = "cam_acoustic_int8.onnx" if quantized else "cam_acoustic.onnx"
        voc_name = "cam_vocoder_int8.onnx" if quantized else "cam_vocoder.onnx"
        cached = (cache_dir / ac_name).is_file() and (cache_dir / voc_name).is_file()
        cache_state = "Cached" if cached else "Missing"
        status = "Active (*)" if m["id"] == active_model else "Available"
        print(f"  {m['id']:<20} {m['name']:<32} {m['size']:<18} {cache_state:<14} {status}")
    print()
    return 0


def command_model(args: argparse.Namespace) -> int:
    """Handle 'cse model' — interactive CAM model profile selection or subcommands."""
    from cse.config.user_config import get_preference, set_preference

    sub = getattr(args, "model_command", None)

    if sub == "current":
        current = get_preference("model") or f"{DEFAULT_CAM_MODEL} (default)"
        print(f"Active Model : {current}")
        return 0

    if sub == "reset":
        set_preference("model", DEFAULT_CAM_MODEL)
        print(f"Model preference reset to default ({DEFAULT_CAM_MODEL}).")
        return 0

    if sub == "set":
        model_id = args.model_id.strip().lower()
        if not validate_cam_model(model_id):
            available = ", ".join(m["id"] for m in CAM_MODELS)
            print(f'Model "{args.model_id}" is not valid.')
            print(f"Available: {available}")
            return 1

        set_preference("model", model_id)
        print(f"\nSelected Model: {model_id}")
        print("Saved\n")
        return 0

    # Interactive selection
    current = get_preference("model") or DEFAULT_CAM_MODEL
    print("\nSelect CAM Model Profile\n")
    for i, m in enumerate(CAM_MODELS, 1):
        marker = " (current)" if m["id"] == current else ""
        print(f"  {i}) {m['name']} [{m['id']}] - {m['size']}{marker}")
    print()

    try:
        choice = input("> ")
        idx = int(choice) - 1
        if idx < 0 or idx >= len(CAM_MODELS):
            print("Invalid selection.")
            return 1
    except (ValueError, EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return 1

    selected = CAM_MODELS[idx]["id"]
    set_preference("model", selected)
    print(f"\nSelected Model: {selected}")
    print("Saved\n")
    return 0


def command_voice(args: argparse.Namespace) -> int:
    """Handle 'cse voice' — interactive CAM voice selection or subcommands."""
    from cse.acoustic.cam.backend import CAMBackend
    from cse.config.user_config import get_preference, set_preference

    sub = getattr(args, "voice_command", None)

    if sub == "current":
        voice = get_preference("voice")
        if not voice:
            print(f"No voice preference saved. Using default ({DEFAULT_CAM_VOICE}).")
        else:
            print(f"Active Voice : {voice}")
        return 0

    if sub == "reset":
        set_preference("backend", "cam")
        set_preference("voice", DEFAULT_CAM_VOICE)
        print(f"Voice preference reset to default ({DEFAULT_CAM_VOICE}).")
        return 0

    if sub == "set":
        raw_voice = args.voice
        backend = CAMBackend()
        if not backend.validate_voice(raw_voice):
            voices = backend.list_voices()
            voice_list = ", ".join(v["id"] for v in voices[:8]) + "..."
            print(f'Voice "{raw_voice}" is not valid.')
            print(f"Available CAM voices include: {voice_list}")
            return 1

        set_preference("backend", "cam")
        set_preference("voice", raw_voice)
        print(f"\nSelected Voice: {raw_voice}")
        print("Saved\n")
        return 0

    # Interactive selection
    backend = CAMBackend()
    voices = backend.list_voices()
    current_voice = get_preference("voice") or DEFAULT_CAM_VOICE

    print("\nSelect Native CAM Voice\n")
    for i, v in enumerate(voices, 1):
        is_current = v["id"].lower() == current_voice.lower()
        marker = " (current)" if is_current else ""
        print(f"  {i}) {v['id']} ({v['speaker']}, {v['style']}){marker}")
    print()

    try:
        choice = input("> ")
        idx = int(choice) - 1
        if idx < 0 or idx >= len(voices):
            print("Invalid selection.")
            return 1
    except (ValueError, EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return 1

    selected = voices[idx]["id"]
    set_preference("backend", "cam")
    set_preference("voice", selected)

    print(f"\nSelected Voice: {selected}")
    print("Saved\n")
    return 0


def command_example(args: argparse.Namespace) -> int:
    """Handle 'cse example' — copy native CAM scaffold scripts into cwd."""
    import shutil
    from pathlib import Path

    scaffold_dir = Path(__file__).parent.parent / "_scaffold"
    if not scaffold_dir.exists():
        print("Error: scaffold directory not found. Reinstall claire-speech-engine.")
        return 1

    target = getattr(args, "backend_name", None)
    force = getattr(args, "force", False)

    all_files = ["example_cam.py", "README.md"]
    if target:
        script = f"example_{target}.py"
        if script not in all_files:
            print(f"Unknown backend '{target}'. Available: cam")
            return 1
        to_copy = [script, "README.md"]
    else:
        to_copy = all_files

    copied = []
    for filename in to_copy:
        src = scaffold_dir / filename
        dst = Path.cwd() / filename
        if dst.exists() and not force:
            print(f"  Skipped {filename} (already exists, use --force to overwrite)")
            continue
        shutil.copy2(str(src), str(dst))
        copied.append(filename)

    if copied:
        print(f"Copied {len(copied)} file(s) to {Path.cwd()}:")
        for f in copied:
            print(f"  {f}")
    else:
        print("Nothing copied (all files already exist).")
    return 0


_RUNTIME_PIP_NAMES: dict[str, str] = {
    "numpy": "numpy",
    "onnxruntime": "onnxruntime",
    "soundfile": "soundfile",
    "sounddevice": "sounddevice",
    "phonemizer": "phonemizer",
    "espeakng_loader": "espeakng-loader",
    "huggingface_hub": "huggingface_hub",
}


def _verify_cam_runtime() -> dict[str, Any]:
    """Verify native CAM runtime packages and eSpeak-ng phonemizer."""
    missing = []
    for mod_name in _RUNTIME_PIP_NAMES:
        try:
            __import__(mod_name)
        except ImportError:
            missing.append(mod_name)

    espeak_ok = False
    if "phonemizer" not in missing and "espeakng_loader" not in missing:
        from cse.acoustic.cam.phonemizer import CAMPhonemizer
        espeak_ok = CAMPhonemizer(language="en-us")._check_espeak()
    return {"missing": missing, "espeak_ok": espeak_ok}


def command_setup(args: argparse.Namespace) -> int:
    """Handle 'cse setup' — install/verify CAM dependencies, set defaults, and download weights."""
    import subprocess
    import sys
    from cse.acoustic.cam.downloader import get_cam_cache_dir, resolve_cam_model_paths
    from cse.config.user_config import get_preference, set_preference

    print("Verifying native CAM runtime dependencies...")
    diag = _verify_cam_runtime()
    if diag["missing"]:
        pip_pkgs = [_RUNTIME_PIP_NAMES[m] for m in diag["missing"]]
        print(f"Installing missing runtime dependencies: {', '.join(pip_pkgs)}...")
        proc = subprocess.run([sys.executable, "-m", "pip", "install", *pip_pkgs])
        if proc.returncode != 0:
            print(f"\nError: Dependency installation failed with exit code {proc.returncode}.")
            return 1
        diag = _verify_cam_runtime()
        if diag["missing"]:
            print(f"\nError: Missing required packages after install: {', '.join(diag['missing'])}")
            return 1

    if not diag["espeak_ok"]:
        print("\nError: eSpeak-ng phonemizer backend is not functional.")
        print("Ensure espeakng-loader (or system espeak-ng) is installed cleanly.")
        return 1

    from cse.acoustic.cam.backend import CAMBackend

    # Ensure native CAM defaults exist and heal stale preferences (e.g. removed legacy voices)
    set_preference("backend", "cam")
    saved_model = (get_preference("model") or "").strip().lower()
    if saved_model not in ("cam-001-int8", "cam-001-fp32"):
        saved_model = DEFAULT_CAM_MODEL
        set_preference("model", saved_model)

    saved_voice = (get_preference("voice") or "").strip()
    if not saved_voice or not CAMBackend().validate_voice(saved_voice):
        set_preference("voice", DEFAULT_CAM_VOICE)

    model_pref = (get_preference("model") or DEFAULT_CAM_MODEL).strip().lower()
    quantized = model_pref != "cam-001-fp32"
    cache_dir = get_cam_cache_dir()
    print(f"Checking CAM ONNX weights in: {cache_dir} ({'INT8' if quantized else 'FP32'})...")

    try:
        acoustic_path, vocoder_path = resolve_cam_model_paths(quantized=quantized)
    except Exception as e:
        print(f"\nError: CAM model download/verification failed: {e}")
        return 1

    print("\nNative CAM setup complete and ready:")
    print(f"  - Backend:  cam")
    print(f"  - Model:    {model_pref}")
    print(f"  - Voice:    {get_preference('voice')}")
    print(f"  - Acoustic: {acoustic_path}")
    print(f"  - Vocoder:  {vocoder_path}")
    return 0
