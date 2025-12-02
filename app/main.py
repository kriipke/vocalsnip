from __future__ import annotations

import os
from io import BytesIO
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydub import AudioSegment

from .audio_processing import build_cut_archive, find_non_silent_segments, normalize_audio

app = FastAPI(title="VocalSnip", description="Stem cutter for non-silent segments")


def settings_dependency():
    return {
        "silence_threshold_dbfs": int(os.getenv("SILENCE_THRESHOLD_DBFS", -40)),
        "min_silence_ms": int(os.getenv("MIN_SILENCE_MS", 750)),
        "padding_ms": int(os.getenv("PADDING_MS", 120)),
        "target_peak_dbfs": float(os.getenv("TARGET_PEAK_DBFS", -1.0)),
        "normalize": os.getenv("NORMALIZE", "true").lower() not in {"0", "false", "no", "off"},
    }


@app.get("/health")
def healthcheck():
    return {"status": "ok"}


@app.post("/cuts")
async def create_cuts(
    file: UploadFile = File(...),
    silence_threshold_dbfs: Annotated[int, Form(default=None)] | None = None,
    min_silence_ms: Annotated[int, Form(default=None)] | None = None,
    padding_ms: Annotated[int, Form(default=None)] | None = None,
    target_peak_dbfs: Annotated[float, Form(default=None)] | None = None,
    normalize: Annotated[bool, Form(default=None)] | None = None,
    settings: dict = Depends(settings_dependency),
):
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        audio = AudioSegment.from_file(BytesIO(raw_bytes))
    except Exception as exc:  # pragma: no cover - defensive message formatting
        raise HTTPException(
            status_code=400, detail=f"Unable to read audio file: {exc}"  # type: ignore[arg-type]
        )

    threshold = silence_threshold_dbfs or settings["silence_threshold_dbfs"]
    silence_ms = min_silence_ms or settings["min_silence_ms"]
    pad_ms = padding_ms or settings["padding_ms"]
    target_dbfs = target_peak_dbfs or settings["target_peak_dbfs"]
    do_normalize = normalize if normalize is not None else settings["normalize"]

    normalized_audio = normalize_audio(audio, target_dbfs) if do_normalize else audio
    segments = find_non_silent_segments(
        normalized_audio,
        silence_threshold_dbfs=threshold,
        min_silence_ms=silence_ms,
        padding_ms=pad_ms,
    )

    if not segments:
        raise HTTPException(status_code=422, detail="No non-silent sections detected with current settings.")

    package_name = os.path.splitext(file.filename or "stem")[0] + "_cuts"
    archive = build_cut_archive(normalized_audio, segments, package_name=package_name)

    headers = {
        "Content-Disposition": f'attachment; filename="{package_name}.zip"',
        "X-Cut-Count": str(len(segments)),
    }

    return StreamingResponse(archive, media_type="application/zip", headers=headers)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
