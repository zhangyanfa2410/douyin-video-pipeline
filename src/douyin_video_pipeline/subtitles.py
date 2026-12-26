"""Subtitle formatting and vertical-screen caption wrapping utilities."""

from __future__ import annotations

import unicodedata
from typing import Iterable, List

from .models import SubtitleCue


def _char_display_width(ch: str) -> int:
    """Return 2 for East Asian wide/fullwidth chars and 1 otherwise."""
    return 2 if unicodedata.east_asian_width(ch) in {"W", "F"} else 1


def wrap_caption_lines(text: str, max_units: int = 24) -> List[str]:
    """Wrap caption text for narrow 9:16 screens using display-width units."""
    if max_units < 4:
        raise ValueError("max_units must be at least 4.")

    normalized = " ".join(text.strip().split())
    if not normalized:
        return []

    lines: List[str] = []
    current: List[str] = []
    current_width = 0

    for ch in normalized:
        w = _char_display_width(ch)
        if current and current_width + w > max_units:
            lines.append("".join(current).strip())
            current = [] if ch == " " else [ch]
            current_width = 0 if ch == " " else w
        else:
            if not current and ch == " ":
                continue
            current.append(ch)
            current_width += w

    if current:
        lines.append("".join(current).strip())

    return [line for line in lines if line]


def format_srt_timestamp(seconds: float) -> str:
    """Format seconds as an SRT timestamp (HH:MM:SS,mmm)."""
    if seconds < 0:
        raise ValueError("Timestamp cannot be negative.")
    total_ms = int(round(seconds * 1000))
    ms = total_ms % 1000
    total_sec = total_ms // 1000
    sec = total_sec % 60
    total_min = total_sec // 60
    minutes = total_min % 60
    hours = total_min // 60
    return f"{hours:02d}:{minutes:02d}:{sec:02d},{ms:03d}"


def format_srt(cues: Iterable[SubtitleCue], max_units: int = 24) -> str:
    """Serialize timed subtitle cues into standard UTF-8 SRT text."""
    blocks: List[str] = []
    for index, cue in enumerate(cues, start=1):
        cue.validate()
        start = format_srt_timestamp(cue.start_sec)
        end = format_srt_timestamp(cue.end_sec)
        wrapped = "\n".join(wrap_caption_lines(cue.text, max_units=max_units))
        blocks.append(f"{index}\n{start} --> {end}\n{wrapped}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")
