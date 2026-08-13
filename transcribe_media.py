#!/usr/bin/env python3
"""Transcribe an audio/video file and save coherent prose as a Word document."""

from __future__ import annotations

import argparse
import re
import sys
import threading
from datetime import datetime
from pathlib import Path
from typing import Sequence


TIMESTAMP_INTERVAL_SECONDS = 5 * 60
LANGUAGE_TOOL_CODES = {"en": "en-US", "pt": "pt-PT"}
SPEECH_FILLERS = {
    "en": ("you know", "I mean", "um", "uh", "erm"),
    "es": ("o sea", "este", "pues", "eh", "em", "mmm"),
    "pt": ("quer dizer", "tipo assim", "hum", "ahn"),
}


def timestamp(seconds: float) -> str:
    total = max(0, round(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Transcribe audio/video into a polished, timestamped .docx file."
    )
    parser.add_argument("input", type=Path, help="audio or video file to transcribe")
    parser.add_argument(
        "-o", "--output", type=Path, help="output .docx path (default: beside input)"
    )
    parser.add_argument(
        "-m",
        "--model",
        default="small",
        help="Whisper model name (default: small; try medium for higher accuracy)",
    )
    parser.add_argument(
        "-l", "--language", help="spoken language code, e.g. es or en (auto-detected by default)"
    )
    parser.add_argument(
        "--no-spellcheck", action="store_true", help="skip spelling and grammar correction"
    )
    parser.add_argument(
        "--verbatim",
        action="store_true",
        help="keep fillers and repetitions instead of polishing spoken language",
    )
    return parser.parse_args(argv)


def make_language_tool(language: str):
    """Create a local LanguageTool checker for Whisper's detected language."""
    import language_tool_python

    code = LANGUAGE_TOOL_CODES.get(language, language)
    return language_tool_python.LanguageTool(code)


def correct_text(tool, text: str) -> str:
    """Correct spelling and grammar while keeping transcript content intact."""
    return tool.correct(text) if tool is not None else text


def make_coherent(text: str, language: str) -> str:
    """Conservatively turn common speech disfluencies into written prose."""
    polished = re.sub(r"\s+", " ", text).strip()
    fillers = SPEECH_FILLERS.get(language.split("-", 1)[0].lower(), ())
    if fillers:
        alternatives = "|".join(
            re.escape(item) for item in sorted(fillers, key=len, reverse=True)
        )
        polished = re.sub(
            rf"(?i)\s*[,;:]?\s*(?<!\w)(?:{alternatives})(?!\w)"
            rf"\s*[,;:]?\s*",
            " ",
            polished,
        )

    polished = re.sub(
        r"(?i)\b([\wÀ-ÖØ-öø-ÿ]+)(?:\s*[,;:]?\s+\1\b)+", r"\1", polished
    )
    polished = re.sub(
        r"(?i)\b((?:[\wÀ-ÖØ-öø-ÿ]+\s+){1,4}[\wÀ-ÖØ-öø-ÿ]+)"
        r"\s*[,;:]?\s+\1\b",
        r"\1",
        polished,
    )
    polished = re.sub(r"\s+([,.;:!?])", r"\1", polished)
    polished = re.sub(r"([,;:])(?:\s*[,;:])+", r"\1", polished)
    polished = re.sub(r"\s+", " ", polished).strip(" ,;:")
    if not polished:
        return ""
    polished = polished[0].upper() + polished[1:]
    if polished[-1] not in ".!?…":
        polished += "."
    return polished


def launch_gui() -> int:
    """Open a small Tkinter front end for selecting input and output files."""
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
    except ImportError:
        print("Error: Tkinter is required for the graphical interface.", file=sys.stderr)
        return 3

    root = tk.Tk()
    root.title("Coherent Transcribe")
    root.resizable(False, False)

    source_var = tk.StringVar()
    output_var = tk.StringVar()
    model_var = tk.StringVar(value="small")
    language_var = tk.StringVar()
    spellcheck_var = tk.BooleanVar(value=True)
    status_var = tk.StringVar(value="Choose an MP4 file and where to save the transcript.")

    frame = ttk.Frame(root, padding=20)
    frame.grid(sticky="nsew")
    frame.columnconfigure(1, weight=1)

    def choose_source() -> None:
        selected = filedialog.askopenfilename(
            title="Choose a video or audio file",
            filetypes=[
                ("Video and audio", "*.mp4 *.mov *.m4a *.mp3 *.wav"),
                ("MP4 video", "*.mp4"),
                ("All files", "*.*"),
            ],
        )
        if selected:
            source_var.set(selected)
            output_var.set(str(Path(selected).with_suffix(".docx")))

    def choose_output() -> None:
        initial = Path(output_var.get() or source_var.get() or "transcript.docx")
        selected = filedialog.asksaveasfilename(
            title="Save transcript as",
            initialdir=str(initial.parent),
            initialfile=initial.name,
            defaultextension=".docx",
            filetypes=[("Word document", "*.docx")],
        )
        if selected:
            output_var.set(selected)

    ttk.Label(frame, text="Video file:").grid(row=0, column=0, sticky="w", pady=5)
    ttk.Entry(frame, textvariable=source_var, width=52).grid(
        row=0, column=1, sticky="ew", padx=8
    )
    ttk.Button(frame, text="Choose…", command=choose_source).grid(row=0, column=2)

    ttk.Label(frame, text="Save as:").grid(row=1, column=0, sticky="w", pady=5)
    ttk.Entry(frame, textvariable=output_var, width=52).grid(
        row=1, column=1, sticky="ew", padx=8
    )
    ttk.Button(frame, text="Choose…", command=choose_output).grid(row=1, column=2)

    ttk.Label(frame, text="Whisper model:").grid(row=2, column=0, sticky="w", pady=5)
    ttk.Combobox(
        frame,
        textvariable=model_var,
        values=("tiny", "base", "small", "medium", "large-v3"),
        state="readonly",
        width=12,
    ).grid(row=2, column=1, sticky="w", padx=8)

    ttk.Label(frame, text="Language:").grid(row=3, column=0, sticky="w", pady=5)
    ttk.Entry(frame, textvariable=language_var, width=12).grid(
        row=3, column=1, sticky="w", padx=8
    )
    ttk.Label(frame, text="Leave blank to detect automatically").grid(
        row=3, column=1, sticky="w", padx=(120, 0)
    )
    ttk.Checkbutton(
        frame, text="Spelling and grammar correction", variable=spellcheck_var
    ).grid(row=4, column=1, sticky="w", padx=8, pady=5)

    status = ttk.Label(frame, textvariable=status_var, wraplength=480)
    status.grid(row=5, column=0, columnspan=3, sticky="w", pady=(12, 8))
    progress = ttk.Progressbar(frame, mode="indeterminate")
    progress.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(0, 12))

    def finish(result: int, output: str) -> None:
        progress.stop()
        transcribe_button.configure(state="normal")
        if result == 0:
            status_var.set(f"Done — saved to {output}")
            messagebox.showinfo("Transcription complete", f"Saved to:\n{output}")
        else:
            status_var.set("Transcription failed. See the Terminal output for details.")
            messagebox.showerror(
                "Transcription failed",
                "The transcript could not be created. See the Terminal output for details.",
            )

    def start_transcription() -> None:
        source = source_var.get().strip()
        output = output_var.get().strip()
        if not source or not Path(source).is_file():
            messagebox.showerror("Choose a file", "Please choose an existing video file.")
            return
        if not output:
            messagebox.showerror("Choose a destination", "Please choose where to save the document.")
            return

        command = [source, "--output", output, "--model", model_var.get()]
        language = language_var.get().strip()
        if language:
            command.extend(("--language", language))
        if not spellcheck_var.get():
            command.append("--no-spellcheck")

        transcribe_button.configure(state="disabled")
        status_var.set("Transcribing… this can take several minutes.")
        progress.start(12)

        def worker() -> None:
            try:
                result = main(command)
            except Exception as exc:
                print(f"Error: {exc}", file=sys.stderr)
                result = 1
            root.after(0, finish, result, str(Path(output).with_suffix(".docx")))

        threading.Thread(target=worker, daemon=True).start()

    transcribe_button = ttk.Button(frame, text="Transcribe", command=start_transcription)
    transcribe_button.grid(row=7, column=0, columnspan=3, pady=(0, 2))

    root.update_idletasks()
    root.minsize(root.winfo_reqwidth(), root.winfo_reqheight())
    root.mainloop()
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    if argv is None and not sys.argv[1:]:
        return launch_gui()
    args = parse_args(argv)
    source = args.input.expanduser().resolve()
    if not source.is_file():
        print(f"Error: file not found: {source}", file=sys.stderr)
        return 2

    output = args.output.expanduser().resolve() if args.output else source.with_suffix(".docx")
    if output.suffix.lower() != ".docx":
        output = output.with_suffix(".docx")
    output.parent.mkdir(parents=True, exist_ok=True)

    try:
        from docx import Document
        from docx.shared import Pt
        from faster_whisper import WhisperModel
    except ImportError as exc:
        print(f"Error: transcription environment is incomplete: {exc}", file=sys.stderr)
        return 3

    print(f"Loading Whisper model '{args.model}'...", flush=True)
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(source),
        language=args.language,
        beam_size=5,
        vad_filter=True,
        condition_on_previous_text=True,
    )
    language = info.language
    print(f"Language: {language} ({info.language_probability:.0%} confidence)", flush=True)

    language_tool = None
    if not args.no_spellcheck:
        try:
            print(f"Loading spelling checker for '{language}'...", flush=True)
            language_tool = make_language_tool(language)
        except Exception as exc:
            print(
                f"Warning: spelling correction is unavailable for '{language}': {exc}",
                file=sys.stderr,
            )

    document = Document()
    document.add_heading(f"Transcript — {source.stem}", level=0)
    document.add_paragraph(
        f"Source: {source.name}\nLanguage: {language}\n"
        f"Created: {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %Z')}"
    )
    document.styles["Normal"].font.name = "Arial"
    document.styles["Normal"].font.size = Pt(11)

    count = 0
    block_number = None
    block_parts: list[str] = []

    def write_block(number: int, parts: list[str]) -> None:
        nonlocal count
        if not parts:
            return
        start = number * TIMESTAMP_INTERVAL_SECONDS
        end = start + TIMESTAMP_INTERVAL_SECONDS
        text = " ".join(parts)
        if not args.verbatim:
            text = make_coherent(text, language)
        text = correct_text(language_tool, text)
        paragraph = document.add_paragraph()
        paragraph.add_run(f"[{timestamp(start)}–{timestamp(end)}] ").bold = True
        paragraph.add_run(text)
        count += 1

    try:
        for segment in segments:
            text = segment.text.strip()
            if not text:
                continue
            current_block = int(segment.start // TIMESTAMP_INTERVAL_SECONDS)
            if block_number is None:
                block_number = current_block
            elif current_block != block_number:
                write_block(block_number, block_parts)
                block_parts = []
                block_number = current_block
            block_parts.append(text)
            print(f"\rTranscribed through {timestamp(segment.end)}", end="", flush=True)
        if block_number is not None:
            write_block(block_number, block_parts)
    finally:
        if language_tool is not None:
            language_tool.close()

    print()
    if count == 0:
        print("Error: no speech was detected; no document was written.", file=sys.stderr)
        return 4
    document.save(output)
    print(f"Saved {count} five-minute transcript blocks to: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
