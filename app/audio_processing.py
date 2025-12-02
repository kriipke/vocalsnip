from __future__ import annotations

import json
from dataclasses import dataclass
from io import BytesIO
from typing import List

from pydub import AudioSegment
from pydub.silence import detect_nonsilent


@dataclass
class CutSegment:
    index: int
    start_ms: int
    end_ms: int
    file_name: str

    @property
    def duration_ms(self) -> int:
        return self.end_ms - self.start_ms


def normalize_audio(audio: AudioSegment, target_dbfs: float) -> AudioSegment:
    if audio.dBFS == float("-inf"):
        return audio
    gain = target_dbfs - audio.dBFS
    return audio.apply_gain(gain)


def find_non_silent_segments(
    audio: AudioSegment,
    *,
    silence_threshold_dbfs: int = -40,
    min_silence_ms: int = 750,
    padding_ms: int = 120,
) -> List[CutSegment]:
    raw_segments = detect_nonsilent(
        audio,
        min_silence_len=min_silence_ms,
        silence_thresh=silence_threshold_dbfs,
    )
    segments: List[CutSegment] = []

    for idx, (start, end) in enumerate(raw_segments, start=1):
        adjusted_start = max(0, start - padding_ms)
        adjusted_end = min(len(audio), end + padding_ms)
        segments.append(
            CutSegment(
                index=idx,
                start_ms=adjusted_start,
                end_ms=adjusted_end,
                file_name=f"cut_{idx:03d}.wav",
            )
        )

    return segments


def build_cut_archive(
    audio: AudioSegment, segments: List[CutSegment], *, package_name: str
) -> BytesIO:
    archive = BytesIO()
    manifest = {
        "package": package_name,
        "duration_ms": len(audio),
        "cuts": [
            {
                "index": segment.index,
                "start_ms": segment.start_ms,
                "end_ms": segment.end_ms,
                "duration_ms": segment.duration_ms,
                "file_name": segment.file_name,
            }
            for segment in segments
        ],
    }

    from zipfile import ZipFile

    with ZipFile(archive, mode="w") as zip_file:
        for segment in segments:
            chunk = audio[segment.start_ms : segment.end_ms]
            buffer = BytesIO()
            chunk.export(buffer, format="wav")
            buffer.seek(0)
            zip_file.writestr(segment.file_name, buffer.read())
        zip_file.writestr("manifest.json", json.dumps(manifest, indent=2))

    archive.seek(0)
    return archive
