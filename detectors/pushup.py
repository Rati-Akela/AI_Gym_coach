from core.base_exercise import BaseExercise


class PushUpDetector(BaseExercise):
    DOWN_THRESHOLD = 90  # elbow angle that counts as a full push-up
    UP_THRESHOLD = 160  # arms locked out
    START_THRESHOLD = 150
    MIN_VISIBILITY = 0.7
    HIP_SAG_TOLERANCE = 0.08

    LEFT_SHOULDER = 11
    LEFT_ELBOW = 13
    LEFT_WRIST = 15
    RIGHT_SHOULDER = 12
    RIGHT_ELBOW = 14
    RIGHT_WRIST = 16
    LEFT_HIP = 23
    RIGHT_HIP = 24
    LEFT_ANKLE = 27
    RIGHT_ANKLE = 28

    def reset_tracking(self):
        super().reset_tracking()
        self._reached_depth = False

    def process(self, landmarks) -> dict:
        if landmarks[self.LEFT_ELBOW].visibility >= landmarks[self.RIGHT_ELBOW].visibility:
            shoulder_idx, elbow_idx, wrist_idx = self.LEFT_SHOULDER, self.LEFT_ELBOW, self.LEFT_WRIST
            hip_idx, ankle_idx = self.LEFT_HIP, self.LEFT_ANKLE
        else:
            shoulder_idx, elbow_idx, wrist_idx = self.RIGHT_SHOULDER, self.RIGHT_ELBOW, self.RIGHT_WRIST
            hip_idx, ankle_idx = self.RIGHT_HIP, self.RIGHT_ANKLE

        elbow_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, elbow_idx),
            self.get_point(landmarks, wrist_idx),
        )

        body_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, hip_idx),
            self.get_point(landmarks, ankle_idx),
        )

        expected_hip_y = (landmarks[shoulder_idx].y + landmarks[ankle_idx].y) / 2
        hip_deviation = landmarks[hip_idx].y - expected_hip_y

        if body_angle > 160:
            body_alignment = "Straight"
        elif body_angle > 140:
            body_alignment = "Slight Bend"
        else:
            body_alignment = "Poor Form"

        if abs(hip_deviation) <= self.HIP_SAG_TOLERANCE:
            hip_status = "LEVEL"
        elif hip_deviation > self.HIP_SAG_TOLERANCE:
            hip_status = "SAGGING"
        else:
            hip_status = "PIKED UP"

        key_landmarks_visible = all(
            landmarks[i].visibility > self.MIN_VISIBILITY for i in (shoulder_idx, elbow_idx, wrist_idx, hip_idx)
        )

        if key_landmarks_visible:
            if elbow_angle < self.START_THRESHOLD and not self._rep_active:
                self._begin_rep()
                self._reached_depth = False

            if elbow_angle < self.DOWN_THRESHOLD:
                self.stage = "down"
                self._reached_depth = True

            faults = set()
            if body_alignment == "Poor Form":
                faults.add("body not in a straight line")
            if hip_status == "SAGGING":
                faults.add("hips sagging")
            elif hip_status == "PIKED UP":
                faults.add("hips too high")
            self._observe(faults)

            if elbow_angle > self.UP_THRESHOLD and self._rep_active:
                if self._reached_depth:
                    self._finish_rep()
                    self.stage = "up"
                else:
                    self._abort_rep("go lower, bend your elbows to 90 degrees")

        return {
            **self.rep_metrics(),
            "elbow_angle": int(elbow_angle),
            "body_alignment": body_alignment,
            "hip_status": hip_status,
        }
