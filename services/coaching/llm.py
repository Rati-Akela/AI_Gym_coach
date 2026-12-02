import logging
import random

from services.config.workout_config import PROMPT

log = logging.getLogger(__name__)


class RuleBasedCoach:
    """Offline coach: short canned cues. Used when no LLM key is configured or the API fails."""

    GENERIC = {
        "workout_started": [
            "Let's go! Get into position and start your first rep.",
            "Time to work. Set your stance and begin.",
        ],
        "set_completed": [
            "Set done, strong work! Breathe and get ready for the next one.",
            "Nice set! Shake it out and go again.",
        ],
        "workout_completed": [
            "Workout complete. Great effort today, now stretch and hydrate.",
        ],
        "no_pose_detected": ["I can't see you. Step back so your whole body is in the frame."],
        "rep_rejected": ["That rep didn't count. Slow down and focus on clean form."],
        "ongoing_form_check": ["Looking good, keep it controlled."],
    }
    ISSUE_CUES = [
        ("not deep enough", "Go a little deeper, bend those knees more."),
        ("leaning too far forward", "Keep your chest up and your back straighter."),
        ("not straight", "Tighten your core and keep your body in one straight line."),
        ("straight line", "That one didn't count. Keep your body in one straight line."),
        ("hips are sagging", "Lift your hips, squeeze your glutes."),
        ("hips sagging", "That one didn't count. Lift your hips and squeeze your glutes."),
        ("hips are too high", "Lower your hips into a straight line."),
        ("hips too high", "That one didn't count. Lower your hips into a straight line."),
        ("go lower", "That one didn't count. Go lower, full range of motion."),
        ("curl higher", "That one didn't count. Curl all the way up to your shoulder."),
        ("press all the way", "That one didn't count. Press all the way up until your arms are straight."),
        ("elbow drifting", "Pin your elbow to your side."),
        ("swinging", "Stop the swing, keep your torso still."),
        ("elbow is drifting", "Pin your elbow to your side."),
        ("arching", "Brace your core, don't arch your lower back."),
        ("brace their core", "Brace your core to protect your back."),
        ("losing balance", "Plant your feet hip-width apart and steady yourself."),
        ("no pose", "I can't see you. Step back so your whole body is in the frame."),
        ("camera frame", "I can't see you. Step back so your whole body is in the frame."),
    ]

    def give_feedback(self, event, issue):
        if issue:
            lowered = issue.lower()
            for needle, cue in self.ISSUE_CUES:
                if needle in lowered:
                    return cue
        return random.choice(self.GENERIC.get(event, self.GENERIC["ongoing_form_check"]))


class LLMCoach:
    """Groq-backed coach. Falls back to the rule-based coach if the API errors or is rate limited."""

    def __init__(self, groq_client, fallback=None):
        self.client = groq_client
        self.history = []
        self.system_prompt = PROMPT
        self.fallback = fallback or RuleBasedCoach()

    def give_feedback(self, event, issue):
        prompt = f"Event: {event}"

        if issue:
            prompt += f" Form Issue: {issue}"

        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.history[-10:],
            {"role": "user", "content": prompt},
        ]

        try:
            response = self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages,
                temperature=0.4,
                timeout=8,
            )
            text = response.choices[0].message.content.strip()
        except Exception as exc:  # network, quota, bad key...
            log.warning("LLM call failed, using rule-based cue: %s", exc)
            return self.fallback.give_feedback(event, issue)

        self.history.append({"role": "assistant", "content": text})
        return text
