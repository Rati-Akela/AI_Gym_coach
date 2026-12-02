from types import SimpleNamespace

import pytest

from services.coaching import voice_pipeline as vp
from services.coaching.llm import LLMCoach, RuleBasedCoach
from services.coaching.tts import TextToSpeech
from services.config import settings


def test_rule_based_coach_maps_issues_to_specific_cues():
    coach = RuleBasedCoach()
    assert "deeper" in coach.give_feedback("ongoing_form_check", "squat is not deep enough").lower()
    assert "swing" in coach.give_feedback("ongoing_form_check", "user is swinging their torso").lower()
    assert "frame" in coach.give_feedback("no_pose_detected", "No pose detected! step into the camera frame.")


@pytest.mark.parametrize(
    "event", ["workout_started", "set_completed", "workout_completed", "no_pose_detected", "ongoing_form_check"]
)
def test_rule_based_coach_always_has_something_to_say(event):
    assert RuleBasedCoach().give_feedback(event, None)


class _Client:
    def __init__(self, text=None, error=None):
        self._text, self._error = text, error
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        if self._error:
            raise self._error
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=f"  {self._text}  "))])


def test_llm_coach_returns_model_text_and_keeps_history():
    coach = LLMCoach(_Client(text="Drive through your heels!"))
    assert coach.give_feedback("ongoing_form_check", "x") == "Drive through your heels!"
    assert coach.history[-1]["role"] == "assistant"


def test_llm_coach_falls_back_when_the_api_fails():
    coach = LLMCoach(_Client(error=RuntimeError("rate limited")))
    text = coach.give_feedback("set_completed", None)
    assert text and coach.history == []


class _Spy:
    def __init__(self):
        self.calls = 0

    def give_feedback(self, event, issue):
        self.calls += 1
        return f"{event}|{issue}"

    def speak(self, text):
        return b"audio"


def test_pipeline_throttles_form_cues_but_never_major_events(monkeypatch):
    spy = _Spy()
    pipeline = vp.VoicePipeline(spy, spy)
    clock = [1000.0]
    monkeypatch.setattr(vp.time, "time", lambda: clock[0])
    bad_squat = {"depth_status": "TOO HIGH"}

    assert pipeline.process_event("ongoing_form_check", "Squats", bad_squat) is not None
    clock[0] += 2
    assert pipeline.process_event("ongoing_form_check", "Squats", bad_squat) is None  # within 5 s
    assert pipeline.process_event("set_completed", "Squats", {}) is not None  # major events always speak
    clock[0] += 6
    assert pipeline.process_event("ongoing_form_check", "Squats", bad_squat) is not None


def test_pipeline_stays_quiet_when_form_is_fine():
    spy = _Spy()
    assert (
        vp.VoicePipeline(spy, spy).process_event("ongoing_form_check", "Squats", {"depth_status": "STANDING"}) is None
    )
    assert spy.calls == 0


@pytest.mark.parametrize(
    "exercise, metrics, needle",
    [
        ("Squats", {"depth_status": "TOO HIGH"}, "not deep enough"),
        ("Squats", {"torso_lean": 70}, "leaning"),
        ("Push-ups", {"hip_status": "SAGGING"}, "sagging"),
        ("Push-ups", {"hip_status": "PIKED UP"}, "too high"),
        ("Biceps Curls (Dumbbell)", {"swing_status": "SWINGING"}, "swinging"),
        ("Biceps Curls (Dumbbell)", {"shoulder_status": "ELBOW DRIFTING"}, "elbow"),
        ("Shoulder Press", {"back_arch_status": "Excessive Arch"}, "arching"),
        ("Lunges", {"balance_status": "OFF BALANCE"}, "balance"),
    ],
)
def test_pipeline_finds_form_issues(exercise, metrics, needle):
    issue = vp.VoicePipeline(None, None)._find_form_issue(exercise, metrics)
    assert issue and needle in issue.lower()


def test_tts_returns_none_for_empty_text_and_survives_network_errors(monkeypatch):
    tts = TextToSpeech()
    assert tts.speak("   ") is None

    def boom(*a, **k):
        raise OSError("offline")

    monkeypatch.setattr("services.coaching.tts.gTTS", boom)
    assert tts.speak("Nice rep") is None


def test_get_secret_prefers_environment(monkeypatch):
    monkeypatch.setenv("SOME_KEY", "from-env")
    assert settings.get_secret("SOME_KEY") == "from-env"
    monkeypatch.delenv("SOME_KEY")
    assert settings.get_secret("SOME_KEY", "fallback") in {"fallback", ""}


def test_rtc_configuration_adds_turn_only_when_configured(monkeypatch):
    for k in ("TURN_URL", "TURN_USERNAME", "TURN_CREDENTIAL"):
        monkeypatch.delenv(k, raising=False)
    assert len(settings.get_rtc_configuration()["iceServers"]) == 1

    monkeypatch.setenv("TURN_URL", "turn:relay.example.com:443?transport=tcp")
    monkeypatch.setenv("TURN_USERNAME", "u")
    monkeypatch.setenv("TURN_CREDENTIAL", "p")
    turn = settings.get_rtc_configuration()["iceServers"][1]
    assert turn == {"urls": ["turn:relay.example.com:443?transport=tcp"], "username": "u", "credential": "p"}


def test_rejected_rep_always_gets_spoken_feedback_and_never_throttled(monkeypatch):
    spy = _Spy()
    pipeline = vp.VoicePipeline(spy, spy)
    monkeypatch.setattr(vp.time, "time", lambda: 1000.0)
    first = pipeline.process_event("rep_rejected", "Squats", {"issue": "Rep not counted: not deep enough"})
    second = pipeline.process_event("rep_rejected", "Squats", {"issue": "Rep not counted: not deep enough"})
    assert first is not None and second is not None


@pytest.mark.parametrize(
    "issue, needle",
    [
        ("Rep not counted: not deep enough, bend your knees more", "deeper"),
        ("Rep not counted: hips sagging", "hips"),
        ("Rep not counted: go lower, bend your elbows to 90 degrees", "lower"),
        ("Rep not counted: curl higher, bring the weight up to your shoulder", "curl"),
        ("Rep not counted: press all the way up until your arms are straight", "press"),
        ("Rep not counted: swinging your torso", "swing"),
    ],
)
def test_offline_coach_explains_why_a_rep_did_not_count(issue, needle):
    assert needle in RuleBasedCoach().give_feedback("rep_rejected", issue).lower()
