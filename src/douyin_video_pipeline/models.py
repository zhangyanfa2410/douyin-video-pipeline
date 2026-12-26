"""Core data models for vertical short-video storyboards."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class CanvasSpec:
    """Output video canvas configuration (defaults to 1080x1920 9:16 vertical)."""

    width: int = 1080
    height: int = 1920
    fps: int = 30

    def validate(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Canvas width and height must be positive integers.")
        if self.width % 2 != 0 or self.height % 2 != 0:
            raise ValueError("Canvas width and height must be even for H.264/YUV420P.")
        if self.fps <= 0 or self.fps > 120:
            raise ValueError("Canvas fps must be between 1 and 120.")


@dataclass(frozen=True)
class ClipSegment:
    """Single source media clip included in the timeline."""

    source: str
    start_sec: float = 0.0
    end_sec: Optional[float] = None
    fit_mode: str = "cover"

    def validate(self) -> None:
        if not self.source or not self.source.strip():
            raise ValueError("ClipSegment.source must be a non-empty path.")
        if self.start_sec < 0:
            raise ValueError("ClipSegment.start_sec cannot be negative.")
        if self.end_sec is not None and self.end_sec <= self.start_sec:
            raise ValueError("ClipSegment.end_sec must be greater than start_sec.")
        if self.fit_mode not in {"cover", "contain"}:
            raise ValueError("ClipSegment.fit_mode must be 'cover' or 'contain'.")

    @property
    def duration_sec(self) -> Optional[float]:
        if self.end_sec is None:
            return None
        return round(self.end_sec - self.start_sec, 4)


@dataclass(frozen=True)
class SubtitleCue:
    """Single timed caption cue."""

    start_sec: float
    end_sec: float
    text: str

    def validate(self) -> None:
        if self.start_sec < 0:
            raise ValueError("SubtitleCue.start_sec cannot be negative.")
        if self.end_sec <= self.start_sec:
            raise ValueError("SubtitleCue.end_sec must be greater than start_sec.")
        if not self.text or not self.text.strip():
            raise ValueError("SubtitleCue.text must be non-empty.")


@dataclass
class StoryboardProject:
    """Complete short-video production specification."""

    title: str
    clips: List[ClipSegment]
    canvas: CanvasSpec = field(default_factory=CanvasSpec)
    voiceover: Optional[str] = None
    bgm: Optional[str] = None
    bgm_volume: float = 0.18
    subtitles: List[SubtitleCue] = field(default_factory=list)

    def validate(self) -> None:
        if not self.title or not self.title.strip():
            raise ValueError("StoryboardProject.title must be non-empty.")
        self.canvas.validate()
        if not self.clips:
            raise ValueError("StoryboardProject must include at least one clip.")
        for clip in self.clips:
            clip.validate()
        if not (0.0 <= self.bgm_volume <= 2.0):
            raise ValueError("StoryboardProject.bgm_volume must be between 0.0 and 2.0.")
        prev_end = -1.0
        for cue in self.subtitles:
            cue.validate()
            if cue.start_sec < prev_end:
                raise ValueError("Subtitle cues must be sorted and non-overlapping.")
            prev_end = cue.end_sec

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "StoryboardProject":
        canvas_raw = raw.get("canvas") or {}
        canvas = CanvasSpec(
            width=int(canvas_raw.get("width", 1080)),
            height=int(canvas_raw.get("height", 1920)),
            fps=int(canvas_raw.get("fps", 30)),
        )
        clips = [
            ClipSegment(
                source=str(item["source"]),
                start_sec=float(item.get("start_sec", 0.0)),
                end_sec=(
                    float(item["end_sec"]) if item.get("end_sec") is not None else None
                ),
                fit_mode=str(item.get("fit_mode", "cover")),
            )
            for item in raw.get("clips", [])
        ]
        subtitles = [
            SubtitleCue(
                start_sec=float(item["start_sec"]),
                end_sec=float(item["end_sec"]),
                text=str(item["text"]),
            )
            for item in raw.get("subtitles", [])
        ]
        project = cls(
            title=str(raw.get("title", "")),
            canvas=canvas,
            clips=clips,
            voiceover=raw.get("voiceover"),
            bgm=raw.get("bgm"),
            bgm_volume=float(raw.get("bgm_volume", 0.18)),
            subtitles=subtitles,
        )
        project.validate()
        return project

    @classmethod
    def from_json_file(cls, path: Path) -> "StoryboardProject":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(data)
