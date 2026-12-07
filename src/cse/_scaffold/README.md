# Claire Speech Engine — Example Scripts

Scaffolded by `cse example`. Each script is a standalone demo.

| File | Purpose | Python Requirement |
|------|---------|-------------------|
| example_cam.py | Native CAM interactive synthesis demo | Python 3.10 – 3.12 |

## Usage

```bash
# Run the script directly
python example_cam.py
python example_cam.py cam-speaker_0-happy   # optional: pick a CAM voice/style

# Configure voice and model preferences
cse voice
```

All scripts write `.wav` files into the output directory (`output/cam/` by default).
