"""Command-line interface for Douyin Video Pipeline."""

from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path
from typing import List, Optional

from .ffmpeg_builder import build_render_command
from .models import StoryboardProject
from .subtitles import format_srt


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dvp",
        description="Automated 9:16 vertical short-video production pipeline.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="Validate a storyboard JSON file.")
    p_validate.add_argument("storyboard", type=Path, help="Path to storyboard JSON.")

    p_srt = sub.add_parser("export-srt", help="Export wrapped SRT subtitles.")
    p_srt.add_argument("storyboard", type=Path, help="Path to storyboard JSON.")
    p_srt.add_argument("-o", "--output", type=Path, required=True, help="Output .srt file.")
    p_srt.add_argument(
        "--max-units",
        type=int,
        default=24,
        help="Maximum display-width units per line (default: 24).",
    )

    p_plan = sub.add_parser(
        "plan-ffmpeg", help="Print the planned FFmpeg command without executing it."
    )
    p_plan.add_argument("storyboard", type=Path, help="Path to storyboard JSON.")
    p_plan.add_argument("-o", "--output", type=Path, required=True, help="Output .mp4 file.")
    p_plan.add_argument(
        "--srt", type=Path, default=None, help="Optional .srt file to burn in."
    )

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    project = StoryboardProject.from_json_file(args.storyboard)

    if args.command == "validate":
        print(
            f"Valid storyboard: '{project.title}' "
            f"({len(project.clips)} clips, {len(project.subtitles)} subtitle cues, "
            f"{project.canvas.width}x{project.canvas.height}@{project.canvas.fps}fps)"
        )
        return 0

    if args.command == "export-srt":
        srt_text = format_srt(project.subtitles, max_units=args.max_units)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(srt_text, encoding="utf-8")
        print(f"Exported {len(project.subtitles)} cues to {args.output}")
        return 0

    if args.command == "plan-ffmpeg":
        cmd = build_render_command(
            project, output_path=args.output, subtitle_path=args.srt
        )
        print(" ".join(shlex.quote(part) for part in cmd))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
