"""Douyin Video Pipeline: modular vertical short-video production toolkit."""

from .ffmpeg_builder import build_render_command, build_video_scale_filter
from .models import CanvasSpec, ClipSegment, StoryboardProject, SubtitleCue
from .subtitles import format_srt, format_srt_timestamp, wrap_caption_lines

__all__ = [
    "CanvasSpec",
    "ClipSegment",
    "StoryboardProject",
    "SubtitleCue",
    "build_render_command",
    "build_video_scale_filter",
    "format_srt",
    "format_srt_timestamp",
    "wrap_caption_lines",
]

__version__ = "0.1.0"
