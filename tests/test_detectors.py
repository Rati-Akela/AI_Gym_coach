"""Rep counting and form gating, driven by synthetic skeletons built from exact joint angles.

A rep must count only when the full range of motion is reached AND no form fault is held during the rep.
"""

import math

import pytest

from core.base_exercise import BaseExercise
from detectors.biceps_curl import BicepsCurlDetector
from detectors.lunges import LungesDetector
from detectors.pushup import PushUpDetector
from detectors.shoulder_press import ShoulderPressDetector
from detectors.squat import SquatDetector
from tests.conftest import joint, make_landmarks

HOLD = 3  # frames per angle: a realistic movement spends several frames at each position


def pose(points):
    """Landmarks from {index: (x, y[, visibility])}; everything else is invisible."""
    lms = make_landmarks()
    for idx, p in points.items():
        lms[idx].x, lms[idx].y = p[0], p[1]
        lms[idx].visibility = p[2] if len(p) > 2 else 0.95
    return lms


def run(detector, angles, build, hold=HOLD):
    out = None
    for angle in angles:
        for _ in range(hold):
            out = detector.process(build(angle))
    return out


class _Probe(BaseExercise):
    def process(self, landmarks): ...


def test_calculate_angle():
    probe = _Probe()
    assert probe.calculate_angle((0, -1), (0, 0), (1, 0)) == pytest.approx(90)
    assert probe.calculate_angle((0, -1), (0, 0), (0, 1)) == pytest.approx(180)
    assert probe.calculate_angle((0, -1), (0, 0), (0, -2)) == pytest.approx(0)
    assert probe.calculate_angle((0, 0), (0, 0), (1, 1)) == 0.0  # degenerate input must not divide by zero


def test_lean_from_vertical():
    assert BaseExercise.lean_from_vertical((0, 0), (0, 1)) == pytest.approx(0)
    assert BaseExercise.lean_from_vertical((1, 0), (0, 1)) == pytest.approx(45)
    assert BaseExercise.lean_from_vertical((1, 1), (0, 1)) == 0.0


# ------------------------------------------------------------------------------ squats
def squat_pose(knee_angle, vis=0.95, lean_dx=0.0):
    knee = (0.5, 0.6)
    hip, ankle = joint(knee_angle, knee)
    return pose({11: (hip[0] + lean_dx, hip[1] - 0.2, vis), 23: (*hip, vis), 25: (*knee, vis), 27: (*ankle, vis)})


FULL_REP = [175, 150, 120, 95, 90, 95, 120, 150, 175]


def test_squat_counts_clean_reps():
    d = SquatDetector()
    for _ in range(3):
        out = run(d, FULL_REP, squat_pose)
    assert (out["reps"], out["rejected_reps"]) == (3, 0)
    assert out["last_rep_feedback"] == "Rep counted"
    assert out["depth_status"] == "STANDING"


def test_squat_with_forward_lean_is_rejected_with_a_reason():
    out = run(SquatDetector(), FULL_REP, lambda a: squat_pose(a, lean_dx=0.4))
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "leaning too far forward" in out["last_rep_feedback"]


def test_a_brief_slip_is_forgiven_but_strict_mode_rejects_it():
    def with_blip(d):
        out = None
        for i, a in enumerate(FULL_REP):
            out = d.process(squat_pose(a, lean_dx=0.4 if i == 4 else 0.0))  # one bad frame at the bottom
        return out

    assert with_blip(SquatDetector())["reps"] == 1
    strict = SquatDetector()
    strict.set_strictness(1)
    assert with_blip(strict)["rejected_reps"] == 1


def test_squat_shallow_attempt_is_rejected_not_counted():
    d = SquatDetector()
    out = run(d, [175, 140, 125, 140, 175], squat_pose)
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "not deep enough" in out["last_rep_feedback"]
    assert out["depth_status"] == "TOO HIGH"
    assert d.process(squat_pose(140))["depth_status"] != "TOO HIGH"  # clears when the next attempt starts


def test_squat_does_not_report_too_high_while_rising_from_good_depth():
    d = SquatDetector()
    statuses = [d.process(squat_pose(a))["depth_status"] for a in FULL_REP]
    assert "TOO HIGH" not in statuses
    assert statuses[4] == "GOOD DEPTH"
    assert statuses[6] == "RISING"


def test_squat_ignores_everything_when_legs_not_visible():
    out = run(SquatDetector(), FULL_REP, lambda a: squat_pose(a, vis=0.3))
    assert (out["reps"], out["rejected_reps"]) == (0, 0)


def test_a_fault_before_the_rep_does_not_poison_it():
    d = SquatDetector()
    run(d, [175], lambda a: squat_pose(a, lean_dx=0.4), hold=20)  # leaning while standing, no rep in progress
    assert run(d, FULL_REP, squat_pose)["reps"] == 1


def test_reset_clears_everything():
    d = SquatDetector()
    run(d, FULL_REP, squat_pose)
    run(d, [175, 140, 175], squat_pose)
    d.reset()
    assert (d.reps, d.rejected_reps, d.stage, d.last_rep_feedback) == (0, 0, None, "")


# --------------------------------------------------------------------------- push-ups
def pushup_pose(elbow_angle, hip_y=0.425):
    elbow = (0.3, 0.55)
    shoulder, wrist = joint(elbow_angle, elbow)
    # shoulder.y = 0.35, ankle.y = 0.5 -> a level hip sits at y = 0.425
    return pose({11: shoulder, 13: elbow, 15: wrist, 23: (0.5, hip_y), 27: (0.8, 0.5)})


PUSHUP_REP = [170, 130, 85, 130, 170]


def test_pushup_counts_clean_reps():
    d = PushUpDetector()
    for _ in range(2):
        out = run(d, PUSHUP_REP, pushup_pose)
    assert (out["reps"], out["rejected_reps"]) == (2, 0)


@pytest.mark.parametrize("hip_y, reason", [(0.6, "hips sagging"), (0.25, "hips too high")])
def test_pushup_with_bad_hips_is_rejected(hip_y, reason):
    out = run(PushUpDetector(), PUSHUP_REP, lambda a: pushup_pose(a, hip_y))
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert reason in out["last_rep_feedback"]


def test_half_pushup_is_rejected():
    out = run(PushUpDetector(), [170, 140, 120, 140, 170], pushup_pose)
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "go lower" in out["last_rep_feedback"]


@pytest.mark.parametrize("hip_y, expected", [(0.425, "LEVEL"), (0.6, "SAGGING"), (0.25, "PIKED UP")])
def test_pushup_hip_status(hip_y, expected):
    assert PushUpDetector().process(pushup_pose(170, hip_y))["hip_status"] == expected


# ---------------------------------------------------------------------- biceps curls
def curl_pose(elbow_angle, hip_shift=0.0, elbow_drift=0.0):
    """Upright torso (hips straight under the shoulders) unless hip_shift tilts it.

    The shoulder-elbow-wrist angle is exact even when the elbow has drifted sideways.
    """
    shoulder = (0.5, 0.4)
    elbow = (0.5 + elbow_drift, 0.6)
    length = math.hypot(elbow[0] - shoulder[0], elbow[1] - shoulder[1])
    ux, uy = (shoulder[0] - elbow[0]) / length, (shoulder[1] - elbow[1]) / length
    t = math.radians(elbow_angle)
    wrist = (
        elbow[0] + 0.2 * (ux * math.cos(t) - uy * math.sin(t)),
        elbow[1] + 0.2 * (ux * math.sin(t) + uy * math.cos(t)),
    )
    return pose(
        {
            11: shoulder,
            12: (shoulder[0] + 0.2, shoulder[1]),
            13: elbow,
            15: wrist,
            23: (shoulder[0] + hip_shift, shoulder[1] + 0.4),
            24: (shoulder[0] + 0.2 + hip_shift, shoulder[1] + 0.4),
        }
    )


CURL_REP = [170, 120, 40, 120, 170]


def test_biceps_curl_counts_clean_reps():
    out = run(BicepsCurlDetector(), CURL_REP * 2, curl_pose)
    assert (out["reps"], out["rejected_reps"]) == (2, 0)


def test_swinging_the_torso_rejects_the_curl():
    out = run(BicepsCurlDetector(), CURL_REP, lambda a: curl_pose(a, hip_shift=0.3))
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "swinging" in out["last_rep_feedback"]


def test_elbow_drifting_rejects_the_curl():
    out = run(BicepsCurlDetector(), CURL_REP, lambda a: curl_pose(a, elbow_drift=0.15))
    assert out["rejected_reps"] == 1 and "elbow" in out["last_rep_feedback"]


def test_half_curl_is_rejected():
    out = run(BicepsCurlDetector(), [170, 120, 90, 120, 170], curl_pose)
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "curl higher" in out["last_rep_feedback"]


# --------------------------------------------------------------------- shoulder press
def press_pose(elbow_angle, arch=False):
    elbow = (0.5, 0.6)
    shoulder, wrist = joint(elbow_angle, elbow)
    hip = (shoulder[0], shoulder[1] + 0.3)
    # standing tall: shoulder-hip-knee ~180 degrees; arching: knee pushed forward to ~120 degrees
    knee = (hip[0] + 0.26, hip[1] + 0.15) if arch else (hip[0], hip[1] + 0.3)
    return pose({11: shoulder, 13: elbow, 15: wrist, 23: hip, 25: knee})


PRESS_REP = [85, 120, 170, 120, 85]


def test_shoulder_press_counts_clean_reps():
    out = run(ShoulderPressDetector(), PRESS_REP * 2, press_pose)
    assert (out["reps"], out["rejected_reps"]) == (2, 0)


def test_press_that_does_not_lock_out_is_rejected():
    out = run(ShoulderPressDetector(), [85, 120, 140, 120, 85], press_pose)
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "press all the way" in out["last_rep_feedback"]


def test_arching_the_back_rejects_the_press():
    out = run(ShoulderPressDetector(), PRESS_REP, lambda a: press_pose(a, arch=True))
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "arching" in out["last_rep_feedback"]


def test_press_needs_the_weights_at_shoulder_height_first():
    d = ShoulderPressDetector()
    out = run(d, [170, 120, 170], press_pose)  # starting with straight arms is not a rep
    assert (out["reps"], out["rejected_reps"]) == (0, 0)


# --------------------------------------------------------------------------- lunges
def lunge_pose(front_knee_angle, sway=0.0):
    front_knee, back_knee = (0.4, 0.6), (0.6, 0.6)
    hip_l, ankle_l = joint(front_knee_angle, front_knee)
    hip_r, ankle_r = joint(170, back_knee)
    shoulder_y = hip_l[1] - 0.2
    return pose(
        {
            11: (hip_l[0] + sway, shoulder_y),
            12: (hip_r[0] + sway, shoulder_y),
            23: hip_l,
            24: hip_r,
            25: front_knee,
            26: back_knee,
            27: ankle_l,
            28: ankle_r,
        }
    )


LUNGE_REP = [175, 130, 90, 130, 175]


def test_lunge_counts_clean_reps():
    out = run(LungesDetector(), LUNGE_REP, lunge_pose)
    assert (out["reps"], out["rejected_reps"]) == (1, 0)
    assert out["balance_status"] == "BALANCED"


def test_lunge_losing_balance_is_rejected():
    out = run(LungesDetector(), LUNGE_REP, lambda a: lunge_pose(a, sway=0.3))
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "losing balance" in out["last_rep_feedback"]


def test_shallow_lunge_is_rejected():
    out = run(LungesDetector(), [175, 140, 125, 140, 175], lunge_pose)
    assert (out["reps"], out["rejected_reps"]) == (0, 1)
    assert "go lower" in out["last_rep_feedback"]
