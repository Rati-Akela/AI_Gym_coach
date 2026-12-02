from core.base_exercise import BaseExercise


class SquatDetector(BaseExercise):
    DOWN_THRESHOLD = 100  # knee angle that counts as full depth
    UP_THRESHOLD = 160  # standing again
    START_THRESHOLD = 150  # knees bent past this = a squat has started
    LEAN_LIMIT = 60  # torso more than this far from vertical = leaning too far forward
    MIN_VISIBILITY = 0.7

    LEFT_HIP = 23
    LEFT_KNEE = 25
    LEFT_ANKLE = 27
    RIGHT_HIP = 24
    RIGHT_KNEE = 26
    RIGHT_ANKLE = 28
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12

    def reset_tracking(self):
        super().reset_tracking()
        self._reached_depth = False
        self._last_attempt_shallow = False

    def process(self, landmarks):
        left_vis = landmarks[self.LEFT_KNEE].visibility
        right_vis = landmarks[self.RIGHT_KNEE].visibility

        if left_vis >= right_vis:
            hip_idx, knee_idx, ankle_idx, shoulder_idx = (
                self.LEFT_HIP,
                self.LEFT_KNEE,
                self.LEFT_ANKLE,
                self.LEFT_SHOULDER,
            )
        else:
            hip_idx, knee_idx, ankle_idx, shoulder_idx = (
                self.RIGHT_HIP,
                self.RIGHT_KNEE,
                self.RIGHT_ANKLE,
                self.RIGHT_SHOULDER,
            )

        hip, knee, ankle, shoulder = (
            self.get_point(landmarks, i) for i in (hip_idx, knee_idx, ankle_idx, shoulder_idx)
        )
        knee_angle = self.calculate_angle(hip, knee, ankle)
        back_angle = self.calculate_angle(shoulder, hip, knee)
        torso_lean = self.lean_from_vertical(shoulder, hip)

        key_landmarks_visible = all(
            landmarks[i].visibility >= self.MIN_VISIBILITY for i in (hip_idx, knee_idx, ankle_idx)
        )

        if key_landmarks_visible:
            if knee_angle < self.START_THRESHOLD and not self._rep_active:
                self._begin_rep()
                self._reached_depth = False
                self._last_attempt_shallow = False

            if knee_angle < self.DOWN_THRESHOLD:
                self.stage = "down"
                self._reached_depth = True

            self._observe({"leaning too far forward"} if torso_lean > self.LEAN_LIMIT else set())

            if knee_angle >= self.UP_THRESHOLD and self._rep_active:
                if self._reached_depth:
                    self._finish_rep()
                    self.stage = "up"
                else:
                    self._abort_rep("not deep enough, bend your knees more")
                    self._last_attempt_shallow = True

        if knee_angle <= self.DOWN_THRESHOLD:
            depth_status = "GOOD DEPTH"
        elif self._last_attempt_shallow:
            depth_status = "TOO HIGH"
        elif self._rep_active:
            depth_status = "RISING" if self._reached_depth else "DESCENDING"
        elif self.stage == "up":
            depth_status = "STANDING"
        else:
            depth_status = "N/A"

        return {
            **self.rep_metrics(),
            "knee_angle": int(knee_angle),
            "back_angle": int(back_angle),
            "torso_lean": int(torso_lean),
            "depth_status": depth_status,
        }
