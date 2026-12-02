from core.base_exercise import BaseExercise


class BicepsCurlDetector(BaseExercise):
    UP_THRESHOLD = 50  # elbow angle at the top of the curl
    DOWN_THRESHOLD = 160  # arm extended
    START_THRESHOLD = 150
    MIN_VISIBILITY = 0.7
    ELBOW_DRIFT_TOLERANCE = 0.06
    SWING_THRESHOLD = 15

    LEFT_SHOULDER = 11
    LEFT_ELBOW = 13
    LEFT_WRIST = 15
    RIGHT_SHOULDER = 12
    RIGHT_ELBOW = 14
    RIGHT_WRIST = 16
    LEFT_HIP = 23
    RIGHT_HIP = 24

    def reset_tracking(self):
        super().reset_tracking()
        self._reached_top = False

    def process(self, landmarks) -> dict:
        if landmarks[self.LEFT_ELBOW].visibility >= landmarks[self.RIGHT_ELBOW].visibility:
            shoulder_idx, elbow_idx, wrist_idx = self.LEFT_SHOULDER, self.LEFT_ELBOW, self.LEFT_WRIST
        else:
            shoulder_idx, elbow_idx, wrist_idx = self.RIGHT_SHOULDER, self.RIGHT_ELBOW, self.RIGHT_WRIST

        elbow_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, elbow_idx),
            self.get_point(landmarks, wrist_idx),
        )

        elbow_drift = abs(landmarks[elbow_idx].x - landmarks[shoulder_idx].x)
        shoulder_status = "STABLE" if elbow_drift <= self.ELBOW_DRIFT_TOLERANCE else "ELBOW DRIFTING"

        shoulder_mid = (
            (landmarks[self.LEFT_SHOULDER].x + landmarks[self.RIGHT_SHOULDER].x) / 2,
            (landmarks[self.LEFT_SHOULDER].y + landmarks[self.RIGHT_SHOULDER].y) / 2,
        )
        hip_mid = (
            (landmarks[self.LEFT_HIP].x + landmarks[self.RIGHT_HIP].x) / 2,
            (landmarks[self.LEFT_HIP].y + landmarks[self.RIGHT_HIP].y) / 2,
        )
        torso_angle = self.lean_from_vertical(shoulder_mid, hip_mid)
        swing_status = "NO SWING" if torso_angle <= self.SWING_THRESHOLD else "SWINGING"

        key_landmarks_visible = all(
            landmarks[i].visibility > self.MIN_VISIBILITY for i in (shoulder_idx, elbow_idx, wrist_idx)
        )

        if key_landmarks_visible:
            if elbow_angle < self.START_THRESHOLD and not self._rep_active:
                self._begin_rep()
                self._reached_top = False

            if elbow_angle < self.UP_THRESHOLD:
                self.stage = "up"
                self._reached_top = True

            faults = set()
            if swing_status == "SWINGING":
                faults.add("swinging your torso")
            if shoulder_status == "ELBOW DRIFTING":
                faults.add("elbow drifting away from your side")
            self._observe(faults)

            if elbow_angle > self.DOWN_THRESHOLD and self._rep_active:
                if self._reached_top:
                    self._finish_rep()
                    self.stage = "down"
                else:
                    self._abort_rep("curl higher, bring the weight up to your shoulder")

        return {
            **self.rep_metrics(),
            "elbow_angle": int(elbow_angle),
            "shoulder_status": shoulder_status,
            "swing_status": swing_status,
        }
