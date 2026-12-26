# Douyin Video Pipeline

An open-source, modular Python pipeline for automated 9:16 vertical short-video production (Douyin / TikTok / Reels).

## Goals & Architecture

This project provides a clean, testable workflow for turning structured storyboards and media assets into vertical short videos:

- **Storyboard Schema (`models.py`)**: JSON-serializable project specs defining 9:16 canvas geometry, video/image segments, voiceover tracks, background music, and subtitle cues.
- **Subtitle Engine (`subtitles.py`)**: Vertical-screen-aware caption wrapping (CJK + Latin width-aware) and standard `.srt` / timed-caption export ready for ASR alignment.
- **FFmpeg Command & Filtergraph Builder (`ffmpeg_builder.py`)**: Deterministic generation of FFmpeg arguments for 9:16 center-crop/pad scaling, crossfade/concat assembly, subtitle burn-in, and BGM audio ducking (`sidechaincompress`).
- **CLI Entrypoint (`cli.py`)**: Inspect, validate, export captions, and preview FFmpeg render plans before executing renders.

## Quick Start

Requires Python 3.9+ (and `ffmpeg` on `PATH` when executing generated render commands).

```bash
# Install in editable mode
pip install -e .

# Validate the example storyboard
python -m douyin_video_pipeline.cli validate examples/sample_storyboard.json

# Export vertical-wrapped SRT subtitles
python -m douyin_video_pipeline.cli export-srt examples/sample_storyboard.json -o output/demo.srt

# Print the planned FFmpeg command without executing it
python -m douyin_video_pipeline.cli plan-ffmpeg examples/sample_storyboard.json -o output/demo.mp4
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Roadmap

- [ ] Whisper / Faster-Whisper word-level ASR timestamp alignment
- [ ] Animated ASS karaoke-style vertical subtitle templates
- [ ] Async batch render queue with progress tracking and retry handling
- [ ] Lightweight local Web UI for storyboard editing and render previews
- [ ] Extended integration tests with synthetic FFmpeg test fixtures

## License

MIT
