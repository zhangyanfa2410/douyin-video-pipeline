"""Unit tests for the Douyin Video Pipeline starter package."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from douyin_video_pipeline.cli import main  # noqa: E402
from douyin_video_pipeline.ffmpeg_builder import (  # noqa: E402
    build_render_command,
    build_video_scale_filter,
)
from douyin_video_pipeline.models import (  # noqa: E402
    CanvasSpec,
    ClipSegment,
    StoryboardProject,
    SubtitleCue,
)
from douyin_video_pipeline.subtitles import (  # noqa: E402
    format_srt,
    format_srt_timestamp,
    wrap_caption_lines,
)


class TestModels(unittest.TestCase):
    def test_sample_storyboard_loads_and_validates(self) -> None:
        sample = ROOT / "examples" / "sample_storyboard.json"
        project = StoryboardProject.from_json_file(sample)
        self.assertEqual(project.title, "vertical-demo-reel")
        self.assertEqual(len(project.clips), 2)
        self.assertEqual(project.clips[0].duration_sec, 4.5)

    def test_overlapping_subtitles_rejected(self) -> None:
        project = StoryboardProject(
            title="overlap-test",
            clips=[ClipSegment(source="a.mp4", start_sec=0.0, end_sec=5.0)],
            subtitles=[
                SubtitleCue(start_sec=0.0, end_sec=2.0, text="First"),
                SubtitleCue(start_sec=1.5, end_sec=3.0, text="Overlap"),
            ],
        )
        with self.assertRaises(ValueError):
            project.validate()

    def test_odd_canvas_dimensions_rejected(self) -> None:
        with self.assertRaises(ValueError):
            CanvasSpec(width=1081, height=1920).validate()


class TestSubtitles(unittest.TestCase):
    def test_srt_timestamp_formatting(self) -> None:
        self.assertEqual(format_srt_timestamp(0.0), "00:00:00,000")
        self.assertEqual(format_srt_timestamp(65.432), "00:01:05,432")
        self.assertEqual(format_srt_timestamp(3661.5), "01:01:01,500")

    def test_cjk_caption_wrapping(self) -> None:
        lines = wrap_caption_lines("这是一个用于竖屏短视频自动字幕换行的测试句子", max_units=16)
        self.assertGreaterEqual(len(lines), 2)
        self.assertEqual("".join(lines), "这是一个用于竖屏短视频自动字幕换行的测试句子")

    def test_format_srt(self) -> None:
        cues = [
            SubtitleCue(start_sec=0.5, end_sec=2.25, text="Hello vertical video"),
        ]
        srt = format_srt(cues, max_units=24)
        self.assertIn("1\n00:00:00,500 --> 00:00:02,250\nHello vertical video", srt)


class TestFFmpegBuilder(unittest.TestCase):
    def test_scale_filters(self) -> None:
        canvas = CanvasSpec(width=1080, height=1920, fps=30)
        self.assertIn("crop=1080:1920", build_video_scale_filter(canvas, "cover"))
        self.assertIn("pad=1080:1920", build_video_scale_filter(canvas, "contain"))

    def test_render_command_includes_concat_ducking_and_subtitles(self) -> None:
        sample = ROOT / "examples" / "sample_storyboard.json"
        project = StoryboardProject.from_json_file(sample)
        cmd = build_render_command(
            project,
            output_path=Path("output/demo.mp4"),
            subtitle_path=Path("output/demo.srt"),
        )
        joined = " ".join(cmd)
        self.assertEqual(cmd[0], "ffmpeg")
        self.assertIn("concat=n=2:v=1:a=0[vcat]", joined)
        self.assertIn("sidechaincompress", joined)
        self.assertIn("subtitles='output/demo.srt'", joined)


class TestCLI(unittest.TestCase):
    def test_cli_validate_and_export_srt(self) -> None:
        sample = ROOT / "examples" / "sample_storyboard.json"
        self.assertEqual(main(["validate", str(sample)]), 0)
        with tempfile.TemporaryDirectory() as tmp:
            out_srt = Path(tmp) / "captions.srt"
            self.assertEqual(
                main(["export-srt", str(sample), "-o", str(out_srt)]),
                0,
            )
            content = out_srt.read_text(encoding="utf-8")
            self.assertIn("00:00:00,200 --> 00:00:03,800", content)


if __name__ == "__main__":
    unittest.main()
