# Coherent Transcribe

Transcribe audio or video locally with Whisper, polish common speech
disfluencies into readable prose, and save timestamped blocks to a Word
document. Audio and transcript text stay on your computer.

## macOS installation

Install Python 3.12 or 3.13 and Java. With Homebrew:

```bash
brew install python@3.13 openjdk
```

Clone the repository and create an isolated environment:

```bash
git clone https://github.com/israel2403/coherent-transcribe.git
cd coherent-transcribe
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
```

The first run downloads the selected Whisper model. LanguageTool uses Java
locally for spelling and grammar correction.

## Usage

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

