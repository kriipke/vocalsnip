from io import BytesIO
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydub import AudioSegment
from pydub.generators import Sine

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.audio_processing import build_cut_archive, find_non_silent_segments, normalize_audio
from app.main import app


def make_test_tone(duration_ms: int, silence_ms: int) -> BytesIO:
    tone = Sine(440).to_audio_segment(duration=duration_ms)
    padded = AudioSegment.silent(duration=silence_ms) + tone + AudioSegment.silent(duration=silence_ms)
    buffer = BytesIO()
    padded.export(buffer, format="wav")
    buffer.seek(0)
    return buffer


def test_find_non_silent_segments_detects_tone():
    buffer = make_test_tone(1000, 500)
    audio = AudioSegment.from_file(buffer)
    segments = find_non_silent_segments(audio, silence_threshold_dbfs=-30, min_silence_ms=300, padding_ms=50)
    assert len(segments) == 1
    segment = segments[0]
    assert segment.start_ms < 500
    assert segment.end_ms > 1500


def test_find_non_silent_segments_handles_all_silence():
    silent_audio = AudioSegment.silent(duration=1200)
    segments = find_non_silent_segments(silent_audio, silence_threshold_dbfs=-20, min_silence_ms=200, padding_ms=0)
    assert segments == []


def test_build_archive_contains_manifest_and_audio():
    buffer = make_test_tone(400, 200)
    audio = AudioSegment.from_file(buffer)
    segments = find_non_silent_segments(audio, silence_threshold_dbfs=-35, min_silence_ms=150, padding_ms=0)
    archive = build_cut_archive(audio, segments, package_name="example")

    from zipfile import ZipFile

    with ZipFile(archive, "r") as zip_file:
        names = zip_file.namelist()
        assert "manifest.json" in names
        assert any(name.endswith(".wav") for name in names)

        manifest = json.loads(zip_file.read("manifest.json"))
        assert manifest["package"] == "example"
        assert manifest["duration_ms"] == len(audio)
        assert manifest["cuts"][0]["file_name"].startswith("cut_001")


@pytest.fixture
def client():
    return TestClient(app)


def test_api_returns_zip(client):
    buffer = make_test_tone(600, 300)
    files = {"file": ("stem.wav", buffer.getvalue(), "audio/wav")}
    response = client.post(
        "/cuts",
        files=files,
        data={"silence_threshold_dbfs": -35, "min_silence_ms": 200, "padding_ms": 50},
    )
    assert response.status_code == 200
    assert response.headers.get("content-type") == "application/zip"
    assert int(response.headers.get("x-cut-count", "0")) >= 1


def test_api_returns_422_when_no_segments(client):
    silent_audio = BytesIO()
    AudioSegment.silent(duration=1500).export(silent_audio, format="wav")
    silent_audio.seek(0)
    response = client.post("/cuts", files={"file": ("silent.wav", silent_audio.getvalue(), "audio/wav")})
    assert response.status_code == 422
    assert "No non-silent sections" in response.text


def test_api_rejects_empty_upload(client):
    response = client.post("/cuts", files={"file": ("empty.wav", b"", "audio/wav")})
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_normalize_audio_keeps_silent_audio_silent():
    silent_audio = AudioSegment.silent(duration=1000)
    normalized = normalize_audio(silent_audio, target_dbfs=-1.0)
    assert normalized.dBFS == float("-inf")


def test_normalize_audio_reaches_target_level():
    audio = Sine(440).to_audio_segment(duration=500).apply_gain(-10)
    normalized = normalize_audio(audio, target_dbfs=-1.0)
    assert normalized.dBFS == pytest.approx(-1.0, abs=1.0)


def test_api_respects_normalize_false(client):
    # Create a tone at a known level (-10 dBFS) with silence padding
    tone = Sine(440).to_audio_segment(duration=600).apply_gain(-10)
    original_dbfs = tone.dBFS
    padded = AudioSegment.silent(duration=300) + tone + AudioSegment.silent(duration=300)

    buffer = BytesIO()
    padded.export(buffer, format="wav")
    buffer.seek(0)

    files = {"file": ("stem.wav", buffer.getvalue(), "audio/wav")}
    # Ask API to skip normalization entirely and to avoid padding on cuts
    response = client.post(
        "/cuts",
        files=files,
        data={
            "silence_threshold_dbfs": -35,
            "min_silence_ms": 150,
            "padding_ms": 0,
            "normalize": False,
        },
    )
    assert response.status_code == 200

    from zipfile import ZipFile

    with ZipFile(BytesIO(response.content), "r") as zip_file:
        # Find first wav cut and measure its loudness
        cut_name = next(name for name in zip_file.namelist() if name.endswith(".wav"))
        cut_audio = AudioSegment.from_file(BytesIO(zip_file.read(cut_name)))
        # Loudness should be close to the original tone level (no normalization applied)
        assert cut_audio.dBFS == pytest.approx(original_dbfs, abs=2.0)
