from types import SimpleNamespace

import pytest

import transcribe_media as app


@pytest.mark.parametrize(
    ("spoken", "language", "expected"),
    [
        (
            "um, I I think, you know, we need to we need to improve this",
            "en",
            "I think we need to improve this.",
        ),
        (
            "este, yo yo creo que, o sea, necesitamos mejorar esto",
            "es",
            "Yo creo que necesitamos mejorar esto.",
        ),
        ("The result matters", "en", "The result matters."),
    ],
)
def test_make_coherent(spoken, language, expected):
    assert app.make_coherent(spoken, language) == expected


def test_timestamp():
    assert app.timestamp(0) == "00:00:00"
    assert app.timestamp(3661) == "01:01:01"


def test_missing_input_does_not_load_models(tmp_path, capsys):
    result = app.main([str(tmp_path / "missing.m4a")])
    assert result == 2
    assert "file not found" in capsys.readouterr().err


def test_explicit_empty_arguments_still_use_cli_parser():
    with pytest.raises(SystemExit):
        app.main([])


def test_cli_writes_polished_word_document(tmp_path, monkeypatch):
    source = tmp_path / "recording.m4a"
    source.write_bytes(b"test fixture")
    output = tmp_path / "notes.docx"

    class FakeWhisperModel:
        def __init__(self, *args, **kwargs):
            pass

        def transcribe(self, *args, **kwargs):
            segments = [
                SimpleNamespace(
                    text=" um, I I think we need to we need to improve this",
                    start=0.0,
                    end=4.0,
                )
            ]
            info = SimpleNamespace(language="en", language_probability=0.99)
            return segments, info

    import faster_whisper

    monkeypatch.setattr(faster_whisper, "WhisperModel", FakeWhisperModel)
    result = app.main([str(source), "--output", str(output), "--no-spellcheck"])

    assert result == 0
    assert output.is_file()

    from docx import Document

    body = "\n".join(paragraph.text for paragraph in Document(output).paragraphs)
    assert "I think we need to improve this." in body
    assert "[00:00:00–00:05:00]" in body
