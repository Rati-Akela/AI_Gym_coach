from core.base_exercise import BaseExercise


class ShoulderPressDetector(BaseExercise):
    UP_THRESHOLD = 160  # arms locked out overhead
    DOWN_THRESHOLD = 90  # weights back at shoulder height
    PRESS_START = 110  # elbow opening past this = a press has started
    MIN_VISIBILITY = 0.7

    LEFT_SHOULDER = 11
    LEFT_ELBOW = 13
    LEFT_WRIST = 15
    RIGHT_SHOULDER = 12
    RIGHT_ELBOW = 14
    RIGHT_WRIST = 16
    LEFT_HIP = 23
    RIGHT_HIP = 24
    LEFT_KNEE = 25
    RIGHT_KNEE = 26

    def reset_tracking(self):
        super().reset_tracking()
        self._ready = False  # weights seen at shoulder height
        self._locked_out = False

    def process(self, landmarks) -> dict:
        if landmarks[self.LEFT_ELBOW].visibility >= landmarks[self.RIGHT_ELBOW].visibility:
            shoulder_idx, elbow_idx, wrist_idx = self.LEFT_SHOULDER, self.LEFT_ELBOW, self.LEFT_WRIST
            hip_idx, knee_idx = self.LEFT_HIP, self.LEFT_KNEE
        else:
            shoulder_idx, elbow_idx, wrist_idx = self.RIGHT_SHOULDER, self.RIGHT_ELBOW, self.RIGHT_WRIST
            hip_idx, knee_idx = self.RIGHT_HIP, self.RIGHT_KNEE

        elbow_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, elbow_idx),
            self.get_point(landmarks, wrist_idx),
        )

        back_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, hip_idx),
            self.get_point(landmarks, knee_idx),
        )

        if elbow_angle >= self.UP_THRESHOLD:
            extension_status = "FULL EXTENSION"
        elif elbow_angle >= 130:
            extension_status = "NEARLY EXTENDED"
        elif elbow_angle >= self.DOWN_THRESHOLD:
            extension_status = "PRESSING"
        else:
            extension_status = "START POSITION"

        if back_angle >= 160:
            back_arch_status = "Neutral"
        elif back_angle >= 140:
            back_arch_status = "Slight Arch"
        else:
            back_arch_status = "Excessive Arch"

        key_landmarks_visible = all(
            landmarks[i].visibility > self.MIN_VISIBILITY for i in (shoulder_idx, elbow_idx, wrist_idx)
        )

        if key_landmarks_visible:
            if elbow_angle < self.DOWN_THRESHOLD:
                if self._rep_active:
                    if self._locked_out:
                        self._finish_rep()
                    else:
                        self._abort_rep("press all the way up until your arms are straight")
                self._ready = True
                self.stage = "down"

            elif elbow_angle > self.PRESS_START and self._ready and not self._rep_active:
                self._begin_rep()
                self._locked_out = False

            if elbow_angle > self.UP_THRESHOLD:
                self.stage = "up"
                if self._rep_active:
                    self._locked_out = True

            self._observe({"arching your lower back"} if back_arch_status == "Excessive Arch" else set())

        return {
            **self.rep_metrics(),
            "elbow_angle": int(elbow_angle),
            "extension_status": extension_status,
            "back_arch_status": back_arch_status,
        }
