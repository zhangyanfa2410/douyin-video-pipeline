"""Deterministic FFmpeg filtergraph and render command builder."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from .models import CanvasSpec, StoryboardProject


def build_video_scale_filter(canvas: CanvasSpec, fit_mode: str = "cover") -> str:
    """Build an FFmpeg video filter chain targeting a 9:16 vertical canvas."""
    canvas.validate()
    w, h, fps = canvas.width, canvas.height, canvas.fps
    if fit_mode == "cover":
        return (
            f"scale={w}:{h}:force_original_aspect_ratio=increase,"
            f"crop={w}:{h},fps={fps},setsar=1"
        )
    if fit_mode == "contain":
        return (
            f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,fps={fps},setsar=1"
        )
    raise ValueError(f"Unsupported fit_mode: {fit_mode}")


def _escape_ffmpeg_path(path: Path) -> str:
    """Escape a filesystem path for use inside FFmpeg filter arguments."""
    posix = path.as_posix()
    return posix.replace(":", "\\:").replace("'", "\\'")


def build_render_command(
    project: StoryboardProject,
    output_path: Path,
    subtitle_path: Optional[Path] = None,
    ffmpeg_bin: str = "ffmpeg",
) -> List[str]:
    """Generate a complete FFmpeg CLI argument list for rendering a storyboard."""
    project.validate()

    cmd: List[str] = [ffmpeg_bin, "-y"]
    filter_parts: List[str] = []
    video_labels: List[str] = []

    for idx, clip in enumerate(project.clips):
        if clip.start_sec > 0:
            cmd.extend(["-ss", f"{clip.start_sec:.3f}"])
        if clip.end_sec is not None:
            cmd.extend(["-to", f"{clip.end_sec:.3f}"])
        cmd.extend(["-i", clip.source])

        scale_chain = build_video_scale_filter(project.canvas, fit_mode=clip.fit_mode)
        label = f"v{idx}"
        filter_parts.append(f"[{idx}:v]{scale_chain}[{label}]")
        video_labels.append(f"[{label}]")

    next_input_idx = len(project.clips)
    voice_idx: Optional[int] = None
    bgm_idx: Optional[int] = None

    if project.voiceover:
        cmd.extend(["-i", project.voiceover])
        voice_idx = next_input_idx
        next_input_idx += 1

    if project.bgm:
        cmd.extend(["-stream_loop", "-1", "-i", project.bgm])
        bgm_idx = next_input_idx
        next_input_idx += 1

    if len(video_labels) == 1:
        video_stream = "v0"
    else:
        concat_inputs = "".join(video_labels)
        filter_parts.append(
            f"{concat_inputs}concat=n={len(video_labels)}:v=1:a=0[vcat]"
        )
        video_stream = "vcat"

    if subtitle_path is not None:
        escaped_srt = _escape_ffmpeg_path(subtitle_path)
        filter_parts.append(f"[{video_stream}]subtitles='{escaped_srt}'[vout]")
        video_stream = "vout"

    audio_map: Optional[str] = None
    if voice_idx is not None and bgm_idx is not None:
        filter_parts.append(
            f"[{bgm_idx}:a]volume={project.bgm_volume:.2f}[bgm_low];"
            f"[bgm_low][{voice_idx}:a]sidechaincompress=threshold=0.05:ratio=6:attack=20:release=250[bgm_duck];"
            f"[{voice_idx}:a][bgm_duck]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )
        audio_map = "[aout]"
    elif voice_idx is not None:
        audio_map = f"{voice_idx}:a"
    elif bgm_idx is not None:
        filter_parts.append(f"[{bgm_idx}:a]volume={project.bgm_volume:.2f}[aout]")
        audio_map = "[aout]"

    cmd.extend(["-filter_complex", ";".join(filter_parts)])
    cmd.extend(["-map", f"[{video_stream}]"])
    if audio_map is not None:
        cmd.extend(["-map", audio_map, "-c:a", "aac", "-b:a", "192k", "-shortest"])

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )
    return cmd
