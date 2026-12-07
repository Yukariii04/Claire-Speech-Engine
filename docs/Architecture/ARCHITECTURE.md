# Claire Speech Engine (CSE) Architecture

This document provides a high-level visual overview of the Claire Speech Engine (CSE) architecture. CSE is a three-tier system that strictly separates speech orchestration from communicative intelligence and native acoustic synthesis.

## High-Level Architecture

The system is structured around three primary architectural layers:

1. **CSE (Complete Engine & Orchestration):** Coordinates system lifecycle, voice registry, audio transport, and public API surfaces (`SpeechEngine` & `VoiceRuntime`).
2. **CPE (Claire Performance Engine):** The communication intelligence layer, responsible for semantic reasoning, communicative intent, and performance planning.
3. **CAM (Claire Acoustic Model):** The sole native acoustic rendering layer, converting the immutable `PerformanceGraph` into 24 kHz speech waveforms via two-stage ONNX Runtime inference.

```mermaid
flowchart TD
    User([User Application]) -->|Text & Context| CSE_API

    subgraph CSE [Claire Speech Engine - Orchestration Layer]
        CSE_API[SpeechEngine API]
        Runtime[Voice Runtime]
        CSE_API --> Runtime
    end

    subgraph CPE [Claire Performance Engine - Reasoning Layer]
        Meaning[Meaning Pass]
        Intent[Intent Pass]
        Planning[Planning Pass]
        GraphBuilder[PerformanceGraph Builder]

        Runtime --> Meaning
        Meaning --> Intent
        Intent --> Planning
        Planning --> GraphBuilder
    end

    subgraph NativeAcoustics [Native Acoustic Layer]
        CAM[Claire Acoustic Model - CAMBackend]
    end

    GraphBuilder -->|PerformanceGraph Contract| CAM
    CAM --> Audio[Speech Audio Waveform 24 kHz]
    Audio -->|SpeechResult| CSE_API
```

## The Data Flow: Text to Audio

The core philosophy of CSE is that **text is not audio**. Text must be *interpreted* into communicative performance, and then that performance is synthesized into speech.

```mermaid
sequenceDiagram
    participant User
    participant CSE as SpeechEngine (CSE)
    participant CPE as Performance Engine (CPE)
    participant CAM as Claire Acoustic Model (CAM)

    User->>CSE: speak("Are we there yet?")
    activate CSE

    CSE->>CPE: Process Text Context
    activate CPE

    Note over CPE: 1. Meaning Pass<br/>(Extract semantic payload)
    Note over CPE: 2. Intent Pass<br/>(Determine communicative goal: "Question")
    Note over CPE: 3. Planning Pass<br/>(Determine delivery: "Rising Pitch, Fast Pace")

    CPE-->>CSE: Return Immutable PerformanceGraph
    deactivate CPE

    CSE->>CAM: translate(PerformanceGraph)
    activate CAM

    Note over CAM: 1. GraphToConditioningAdapter<br/>(Phonemes + 6 conditionings)
    Note over CAM: 2. cam_acoustic.onnx (100-mel + durations)
    Note over CAM: 3. cam_vocoder.onnx (24 kHz waveform)

    CAM-->>CSE: Return SpeechResult (WAV path & metadata)
    deactivate CAM

    CSE-->>User: Return SpeechResult
    deactivate CSE
```

## Core Components Explained

### 1. `SpeechEngine` (CSE)
The `SpeechEngine` is the primary public entry point for applications integrating CSE. It hides lifecycle complexity behind `load_backend("cam")`, `load_voice(...)`, `speak(...)`, and `shutdown()`.

### 2. Claire Performance Engine (CPE)
CPE transforms raw text and optional character state through deterministic **Reasoning Passes**:
- **Meaning:** What does this text literally communicate?
- **Intent:** What communicative goal is being pursued? (e.g., `question`, `exclamation`, `statement`).
- **Planning:** How should the voice deliver this? (e.g., `pitch_contour`, `pace`, `emphasis`).

CPE outputs an immutable **PerformanceGraph** (`text`, `character_state`, `semantics`, `intent`, `plan`) that serves as the contract for CAM.

### 3. Claire Acoustic Model (CAM)
- **CAM (`CAMBackend`):** Renders `PerformanceGraph` inputs natively into 24 kHz speech using two ONNX Runtime stages: acoustic mel prediction (`cam_acoustic*.onnx`) and neural vocoding (`cam_vocoder*.onnx`), supporting 4 speakers across 8 expressive Expresso READ styles.

## `SpeechResult`
A `SpeechResult` (`cse.acoustic.backend.result.SpeechResult`) is the immutable output object returned upon successful synthesis. Synthesis errors raise typed exceptions (`SpeechGenerationError` or `SpeechEngineError`) rather than returning failed objects:
- `success`: Boolean synthesis status.
- `audio_path`: Path to the generated WAV file.
- `duration_seconds`, `sample_rate`, `channels`: Audio metrics (`24000 Hz`, mono).
- `backend` (`"cam"`) and `voice`: Active backend ID and resolved voice ID.
- `metadata`: Optional backend-specific metadata dictionary.
