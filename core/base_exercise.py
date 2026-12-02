import math
from abc import ABC, abstractmethod


class BaseExercise(ABC):
    """Shared maths plus form-gated rep tracking.

    A rep only counts when the whole movement is done properly:
      * the full range of motion is reached (e.g. squat below 100 degrees at the knee), and
      * no form fault is held for `fault_frames` consecutive frames while the rep is in progress.
    Anything else is rejected with a reason, so reps are never inflated by half reps or sloppy form.
    """

    DEFAULT_FAULT_FRAMES = 6

    def __init__(self):
        self.fault_frames = self.DEFAULT_FAULT_FRAMES
        self.reset_tracking()

    # ------------------------------------------------------------------ rep tracking
    def reset_tracking(self):
        self.reps = 0  # valid reps only
        self.rejected_reps = 0
        self.stage = None
        self.last_rep_feedback = ""
        self._rep_active = False
        self._rep_faults = []
        self._fault_streak = {}

    def set_strictness(self, fault_frames: int) -> None:
        """Fewer frames = stricter (a short slip is enough to reject the rep)."""
        self.fault_frames = max(1, int(fault_frames))

    def _begin_rep(self) -> None:
        if not self._rep_active:
            self._rep_active = True
            self._rep_faults = []
            self._fault_streak = {}

    def _observe(self, faults: set) -> None:
        """Feed the faults visible in the current frame; a fault counts once it has been held long enough."""
        if not self._rep_active:
            return

        for fault in faults:
            self._fault_streak[fault] = self._fault_streak.get(fault, 0) + 1
            if self._fault_streak[fault] >= self.fault_frames and fault not in self._rep_faults:
                self._rep_faults.append(fault)

        for fault in list(self._fault_streak):
            if fault not in faults:
                self._fault_streak[fault] = 0

    def _finish_rep(self) -> bool:
        """Range of motion completed. Counts the rep only if no form fault was recorded."""
        self._rep_active = False

        if self._rep_faults:
            self.rejected_reps += 1
            self.last_rep_feedback = "Rep not counted: " + "; ".join(self._rep_faults)
            return False

        self.reps += 1
        self.last_rep_feedback = "Rep counted"
        return True

    def _abort_rep(self, reason: str) -> None:
        """The movement was started but not completed (e.g. a half squat)."""
        if self._rep_active:
            self._rep_active = False
            self.rejected_reps += 1
            self.last_rep_feedback = f"Rep not counted: {reason}"

    def rep_metrics(self) -> dict:
        return {
            "reps": self.reps,
            "rejected_reps": self.rejected_reps,
            "last_rep_feedback": self.last_rep_feedback,
        }

    # ------------------------------------------------------------------ geometry
    def calculate_angle(self, a, b, c):
        ax, ay = a[0] - b[0], a[1] - b[1]
        cx, cy = c[0] - b[0], c[1] - b[1]

        dot = ax * cx + ay * cy

        mag_a = math.sqrt(ax**2 + ay**2)
        mag_c = math.sqrt(cx**2 + cy**2)

        if mag_a * mag_c == 0:
            return 0.0

        cos_angle = max(-1.0, min(1.0, dot / (mag_a * mag_c)))

        return math.degrees(math.acos(cos_angle))

    def get_point(self, landmarks, idx):
        p = landmarks[idx]

        return (p.x, p.y)

    @staticmethod
    def lean_from_vertical(upper, lower) -> float:
        """Angle in degrees between the line lower->upper and the vertical (0 = perfectly upright)."""
        dx, dy = abs(upper[0] - lower[0]), abs(upper[1] - lower[1])
        return math.degrees(math.atan2(dx, dy)) if dy else 0.0

    @abstractmethod
    def process(self, landmarks):
        pass

    def reset(self):
        self.reset_tracking()
