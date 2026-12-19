# VoiceOver

VoiceOver is a Windows-first project with a local desktop application and a separate web-based recording studio. It is designed around a dark navy/blue/purple gradient theme and plain-language controls.

## Important: what this first code release does

This repository is a working **starter foundation**, not a finished AI voice changer. It currently includes:

- A PySide6 Windows desktop interface with Dashboard, Voice Models, Audio Settings, Settings and Recording Studio pages.
- Local voice-profile creation, renaming, selection, deletion and settings storage.
- Import storage for ONNX, ZIP, PTH and INDEX model files.
- Microphone/speaker selection and an audio pass-through monitor.
- A basic VoiceOver Studio website with temporary audio upload and explicit upload deletion.
- Basic tests and Windows launch scripts.

It does **not** yet perform AI voice conversion, train AI models, clean recordings with AI, create previews, edit recordings, or provide production-grade recovery/diagnostics. The audio callback currently passes microphone audio through unchanged. The web upload endpoint stores a temporary file; it is not a training service. Those functions need a compatible inference model/runtime and a separate training compute service. This is stated clearly in the interface rather than pretending those features work.

## Requirements

- Windows 10 or 11
- Python 3.11 (recommended for this starter release)
- A microphone and speakers/headphones

## Install

1. Download or clone this repository.
2. Install Python 3.11 from the official Python website. During setup, enable the option to add Python to PATH if available.
3. Open the repository folder.
4. Double-click `scripts\setup_windows.bat`.
5. When setup finishes, double-click `scripts\start_voiceover.bat`.

You can also use PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
python -m voiceover
```

If Windows blocks script activation, run the batch files instead; they do not require PowerShell activation.

## Start the website

Run `scripts\start_studio.bat`, then open `http://127.0.0.1:8765` in a browser. The website is local-only by default. Do not expose it to the public internet as-is. It has no account system or access controls.

## Run tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Model safety

Imported files are copied as data and are not executed by the profile manager. In particular, `.pth` files may contain serialized Python objects and must never be loaded from untrusted sources using ordinary pickle-based loading. A future inference adapter must use a safe, documented model-loading method and validate model format, size and compatibility before loading.

Only create or use a voice model from your own voice or a voice for which you have clear permission. Do not use VoiceOver to mislead people about who is speaking.

## Project layout

```text
VoiceOver/
├── voiceover/
│   ├── audio/          # Local audio engine foundation
│   ├── models/         # Local profile and model-file storage
│   └── ui/             # Windows desktop interface
├── studio/             # Local web studio and upload API
├── tests/              # Automated tests
├── scripts/            # Windows setup and launch files
├── pyproject.toml
└── README.md
```

## Planned integration work

A production release still needs a selected and tested AI voice-conversion engine, model-format adapters, cloud training worker, recording editor, quality analysis, training history, preview generation, download packaging, microphone hot-swap/recovery, crash recovery, performance telemetry, hotkeys, backup/restore and the remaining approved features. Each should be implemented and benchmarked before being described as complete.

## License

MIT. See `LICENSE`.
