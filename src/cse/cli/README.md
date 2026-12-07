# Claire Speech Engine CLI

A minimal, fast command-line interface for managing native CAM model profiles, voices, and setup.

## Usage

```bash
# Get help
cse help

# Check version
cse version

# Install/verify CAM dependencies, set defaults, and download ONNX weights
cse setup

# List available CAM model profiles and local cache status
cse models

# Interactively select a CAM model profile (INT8 / FP32)
cse model

# Check currently selected model profile
cse model current

# Manually set default model profile
cse model set cam-001-int8

# Reset model preference to default
cse model reset

# Interactively select a default CAM speaker/style voice
cse voice

# Check your currently selected voice
cse voice current

# Manually set your default CAM voice
cse voice set cam-speaker_0-happy

# Reset voice preferences to default
cse voice reset

# Copy runnable CAM example script into the current directory
cse example
```
