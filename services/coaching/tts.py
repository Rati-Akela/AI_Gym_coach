import logging
from io import BytesIO

from gtts import gTTS

log = logging.getLogger(__name__)


class TextToSpeech:
    def speak(self, text, lang="en"):
        """Return MP3 bytes, or None if there is nothing to say or the speech service is unreachable."""
        cleaned = (text or "").strip()

        if not cleaned:
            return None

        try:
            buffer = BytesIO()
            gTTS(text=cleaned, lang=lang).write_to_fp(buffer)
            buffer.seek(0)
            return buffer.read()
        except Exception as exc:
            log.warning("Text-to-speech failed, showing text only: %s", exc)
            return None
