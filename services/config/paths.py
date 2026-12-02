"""Project paths, independent of the directory the app is launched from."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = ROOT / "static"
MODEL_PATH = ROOT / "ml_models" / "pose_landmarker_full.task"
