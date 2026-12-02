import av
import numpy as np

from services.vision.exercise_video_processor import VideoProcessorClass


def frame(color=(30, 30, 30), size=(480, 640)):
    img = np.full((*size, 3), color, dtype=np.uint8)
    return av.VideoFrame.from_ndarray(img, format="bgr24")


def test_processor_loads_the_model_and_handles_an_empty_scene():
    proc = VideoProcessorClass()
    out = proc.recv(frame())
    assert out.width == 640 and out.height == 480
    assert proc.get_latest_metrics() == {"pose_detected": False}


def test_processor_survives_many_rapid_frames():
    proc = VideoProcessorClass()
    for _ in range(15):  # MediaPipe VIDEO mode rejects non-increasing timestamps
        proc.recv(frame())
    assert proc._last_timestamp_ms > 0


def test_exercise_can_be_switched_thread_safely():
    proc = VideoProcessorClass()
    proc.set_exercise("Lunges")
    assert proc.get_exercise() == "Lunges"
