from importlib.util import find_spec
from io import BytesIO
from threading import Lock

from fastapi import HTTPException

from ..repositories.db import ROOT

MODEL = ROOT / "models/faster-whisper-small"
LOCK = Lock()
_model = None


def ready():
    return find_spec("faster_whisper") is not None and all(
        (MODEL / name).is_file() for name in ("model.bin", "config.json", "tokenizer.json")
    )


def transcribe(audio: bytes, language: str = "ko"):
    global _model
    if not ready():
        raise HTTPException(503, "로컬 음성 모델이 없습니다. START.md를 확인하세요.")
    if not LOCK.acquire(blocking=False):
        raise HTTPException(409, "이전 음성을 처리 중입니다.")
    try:
        from faster_whisper import WhisperModel
        from av import open as open_audio
        from faster_whisper.audio import decode_audio

        # Limit decoding to a short, in-memory recording.
        with open_audio(BytesIO(audio), mode="r", format="webm", options={"protocol_whitelist": "pipe"}) as stream:
            if not stream.streams.audio:
                raise ValueError()
            duration = 0
            for frame in stream.decode(audio=0):
                duration += frame.samples / frame.sample_rate
                if duration > 22:
                    raise HTTPException(413, "녹음 시간이 너무 깁니다.")
        samples = decode_audio(BytesIO(audio))
        if _model is None:
            _model = WhisperModel(str(MODEL), device="cpu", compute_type="int8", local_files_only=True)
        segments, _ = _model.transcribe(samples, language=language, vad_filter=True, beam_size=3)
        return {"text": " ".join(s.text.strip() for s in segments).strip()}
    except HTTPException:
        raise
    except (ValueError, EOFError):
        raise HTTPException(422, "녹음을 확인하세요.")
    except Exception:
        raise HTTPException(503, "로컬 모델 실행 실패. 설치 상태를 확인하세요.")
    finally:
        LOCK.release()
