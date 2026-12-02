"""Guards against dependency combinations that import fine alone but break the app together."""


def test_pyarrow_works_with_the_installed_numpy():
    # streamlit custom components (the camera widget) need a working pyarrow; recent pyarrow needs NumPy 2
    # while mediapipe 0.10.14 needs NumPy 1, which is why requirements.txt pins both.
    import numpy
    import pyarrow

    assert pyarrow.array(numpy.arange(3)).to_pylist() == [0, 1, 2]


def test_mediapipe_and_opencv_import_together():
    import cv2
    import mediapipe

    assert cv2.__version__ and mediapipe.__version__
