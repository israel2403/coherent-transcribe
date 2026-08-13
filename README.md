# Coherent Transcribe

Transcribe audio or video locally with Whisper, polish common speech
disfluencies into readable prose, and save timestamped blocks to a Word
document. Audio and transcript text stay on your computer.

## macOS installation

After cloning the repository, use the one-command setup and launcher:

```bash
cd coherent-transcribe
./run-macos.command
```

The launcher installs Python, Tkinter, and Java through Homebrew when needed,
creates `.venv`, installs the Python dependencies, and opens the GUI. Later
runs use the same command and reuse the existing environment.

[Homebrew](https://brew.sh) must already be installed. If you prefer to set up
the project manually:

```bash
brew install python@3.13 python-tk@3.13 openjdk
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
```

The first run downloads the selected Whisper model. LanguageTool uses Java
locally for spelling and grammar correction.

## Usage

Open the graphical interface (recommended on macOS):

```bash
transcribe
```

Choose the MP4 (or another audio/video file), choose where to save the Word
document, and click **Transcribe**. The window stays responsive while Whisper
works. The first run may take longer because it downloads the selected model.

You can also use the command line:

```bash
transcribe recording.m4a
transcribe interview.mp4 --language es
transcribe recording.m4a --model medium --output notes.docx
```

Coherence cleanup is enabled by default. Use `--verbatim` to preserve fillers
and repetitions, or `--no-spellcheck` if Java is unavailable.

## Development and tests

```bash
python -m pip install -e '.[dev]'
pytest
```
