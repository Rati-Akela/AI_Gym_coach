from core.base_exercise import BaseExercise


class LungesDetector(BaseExercise):
    DOWN_THRESHOLD = 100  # front-knee angle that counts as a full lunge
    UP_THRESHOLD = 160
    START_THRESHOLD = 150
    MIN_VISIBILITY = 0.7
    BALANCE_TOLERANCE = 0.10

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

    def process(self, landmarks) -> dict:
        left_knee_angle = self.calculate_angle(
            self.get_point(landmarks, self.LEFT_HIP),
            self.get_point(landmarks, self.LEFT_KNEE),
            self.get_point(landmarks, self.LEFT_ANKLE),
        )
        right_knee_angle = self.calculate_angle(
            self.get_point(landmarks, self.RIGHT_HIP),
            self.get_point(landmarks, self.RIGHT_KNEE),
            self.get_point(landmarks, self.RIGHT_ANKLE),
        )

        if left_knee_angle <= right_knee_angle:
            front_knee_angle = left_knee_angle
            hip_idx, knee_idx, ankle_idx, shoulder_idx = (
                self.LEFT_HIP,
                self.LEFT_KNEE,
                self.LEFT_ANKLE,
                self.LEFT_SHOULDER,
            )
        else:
            front_knee_angle = right_knee_angle
            hip_idx, knee_idx, ankle_idx, shoulder_idx = (
                self.RIGHT_HIP,
                self.RIGHT_KNEE,
                self.RIGHT_ANKLE,
                self.RIGHT_SHOULDER,
            )

        torso_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, hip_idx),
            self.get_point(landmarks, knee_idx),
        )

        shoulder_mid_x = (landmarks[self.LEFT_SHOULDER].x + landmarks[self.RIGHT_SHOULDER].x) / 2
        hip_mid_x = (landmarks[self.LEFT_HIP].x + landmarks[self.RIGHT_HIP].x) / 2
        balance_status = "BALANCED" if abs(shoulder_mid_x - hip_mid_x) <= self.BALANCE_TOLERANCE else "OFF BALANCE"

        key_landmarks_visible = all(
            landmarks[i].visibility > self.MIN_VISIBILITY for i in (hip_idx, knee_idx, ankle_idx)
        )

        if key_landmarks_visible:
            if front_knee_angle < self.START_THRESHOLD and not self._rep_active:
                self._begin_rep()
                self._reached_depth = False

            if front_knee_angle < self.DOWN_THRESHOLD:
                self.stage = "down"
                self._reached_depth = True

            self._observe({"losing balance"} if balance_status == "OFF BALANCE" else set())

            if front_knee_angle > self.UP_THRESHOLD and self._rep_active:
                if self._reached_depth:
                    self._finish_rep()
                    self.stage = "up"
                else:
                    self._abort_rep("go lower, bend your front knee to 90 degrees")

        return {
            **self.rep_metrics(),
            "front_knee_angle": int(front_knee_angle),
            "torso_angle": int(torso_angle),
            "balance_status": balance_status,
        }
