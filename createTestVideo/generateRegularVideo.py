"""Create synthetic action/no-action videos used by the packet-capture experiments."""

from __future__ import annotations

import argparse
from pathlib import Path

ACTION_SEGMENT = "action"
NO_ACTION_SEGMENT = "no_action"
DEFAULT_FPS = 30
SCRIPT_DIR = Path(__file__).resolve().parent
RAW_VIDEO_DIR = SCRIPT_DIR / "rawVideos"
DEFAULT_ACTION_CLIP = RAW_VIDEO_DIR / "8sAction.mp4"
DEFAULT_NO_ACTION_CLIP = RAW_VIDEO_DIR / "1sNoAction.mp4"
VIDEO_PRESETS = {
    "34s": [
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 34),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 34),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 34),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 10),
    ],
    "76s": [
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 76),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 76),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 76),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 10),
    ],
    "100s": [
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 100),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 100),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 100),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 10),
    ],
    "118s": [
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 118),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 118),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 118),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 10),
    ],
    "244s": [
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 244),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 244),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 244),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 10),
    ],
    "300s": [
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 300),
        (ACTION_SEGMENT, 1),
        (NO_ACTION_SEGMENT, 10),
    ],
}


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line interface for test video generation."""
    parser = argparse.ArgumentParser(
        description="Generate a synthetic test video by alternating fixed action and no-action clips."
    )
    parser.add_argument(
        "--preset",
        choices=sorted(VIDEO_PRESETS),
        default="244s",
        help="Named segment schedule to render.",
    )
    parser.add_argument(
        "--output",
        help="Output video filename. Defaults to createTestVideo/Video_<preset>.mp4.",
    )
    parser.add_argument("--fps", type=int, default=DEFAULT_FPS, help="Frames per second for the output video.")
    parser.add_argument("--action-clip", default=str(DEFAULT_ACTION_CLIP), help="Path to the action source clip.")
    parser.add_argument(
        "--no-action-clip",
        default=str(DEFAULT_NO_ACTION_CLIP),
        help="Path to the no-action source clip.",
    )
    return parser


def load_clip_frames(video_path: str | Path) -> list:
    """Read every frame from a source clip so it can be replayed as a segment."""
    cv2 = _import_cv2()
    capture = cv2.VideoCapture(str(video_path))
    frames = []

    while True:
        success, frame = capture.read()
        if not success:
            break
        frames.append(frame)

    capture.release()
    if not frames:
        raise ValueError(f"Could not read any frames from {video_path}")
    return frames


def create_composite_video(
    output_path: str | Path,
    segments: list[tuple[str, int]],
    action_frames: list,
    no_action_frames: list,
    fps: int,
) -> Path:
    """Write the configured segment sequence into a single MP4 output file."""
    cv2 = _import_cv2()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    height, width, _ = action_frames[0].shape
    video_writer = cv2.VideoWriter(
        str(output_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )

    clip_map = {
        ACTION_SEGMENT: action_frames,
        NO_ACTION_SEGMENT: no_action_frames,
    }

    for segment_type, repeat_count in segments:
        if segment_type not in clip_map:
            raise ValueError(f"Unsupported segment type: {segment_type}")

        for _ in range(repeat_count):
            for frame in clip_map[segment_type]:
                video_writer.write(frame)

    video_writer.release()
    return output_path


def main() -> None:
    """Load the source clips and generate the requested preset video."""
    args = build_parser().parse_args()
    output_path = Path(args.output) if args.output else SCRIPT_DIR / f"Video_{args.preset}.mp4"

    action_frames = load_clip_frames(args.action_clip)
    no_action_frames = load_clip_frames(args.no_action_clip)
    created_video = create_composite_video(
        output_path=output_path,
        segments=VIDEO_PRESETS[args.preset],
        action_frames=action_frames,
        no_action_frames=no_action_frames,
        fps=args.fps,
    )
    print(f"Created test video at {created_video}")


def _import_cv2():
    """Import OpenCV lazily so CLI help works before dependencies are installed."""
    try:
        import cv2
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "opencv-python is required for video generation. Install dependencies with `pip install -r requirements.txt`."
        ) from exc

    return cv2


if __name__ == "__main__":
    main()
