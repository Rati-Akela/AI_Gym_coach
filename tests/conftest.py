import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def make_landmarks(**points):
    """33 MediaPipe-style landmarks. points: index -> (x, y[, visibility]); the rest are off-screen/invisible."""
    lms = [SimpleNamespace(x=0.0, y=0.0, visibility=0.0) for _ in range(33)]
    for idx, p in points.items():
        lms[idx] = SimpleNamespace(x=p[0], y=p[1], visibility=p[2] if len(p) > 2 else 0.95)
    return lms


def joint(angle_deg, vertex, length=0.2):
    """Return (a, c): points `length` from `vertex` that form `angle_deg` at the vertex (a points straight up)."""
    import math

    a = (vertex[0], vertex[1] - length)
    t = math.radians(angle_deg)
    c = (vertex[0] + length * math.sin(t), vertex[1] - length * math.cos(t))
    return a, c


@pytest.fixture
def lm():
    return make_landmarks
