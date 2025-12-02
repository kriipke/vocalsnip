# VocalSnip v2 Usage Guide

VocalSnip v2 packages non-silent regions of a stem into a portable zip archive. This guide explains how to run the service,
configure silence detection, and interpret the returned manifest.

## Running the service
1. Ensure `ffmpeg` is installed (required by `pydub`).
2. Install dependencies: `pip install -r requirements.txt`.
3. Start the API locally: `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
4. Visit `http://localhost:8000/docs` for interactive exploration.

### Docker
Build and run the containerized service:
```bash
docker build -t vocalsnip .
docker run -p 8000:8000 vocalsnip
```

## Request parameters
`POST /cuts` accepts `multipart/form-data` with the following fields:

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `file` | binary | required | Input stem (wav, mp3, etc.) |
| `silence_threshold_dbfs` | int | `SILENCE_THRESHOLD_DBFS` env or `-40` | dBFS threshold below which audio counts as silence |
| `min_silence_ms` | int | `MIN_SILENCE_MS` env or `750` | Minimum silence duration that triggers a split |
| `padding_ms` | int | `PADDING_MS` env or `120` | Extra context before/after each detected segment |
| `target_peak_dbfs` | float | `TARGET_PEAK_DBFS` env or `-1.0` | Peak normalization target applied before detection |
| `normalize` | bool | `NORMALIZE` env or `true` | Disable normalization when `false` |

Environment variables set process-wide defaults when form fields are omitted. All parameters are validated server-side; invalid
values will yield a `400` response.

## Response payloads
Successful requests return `application/zip` with the following contents:
- `cut_###.wav` files: one per non-silent segment.
- `manifest.json`: metadata describing the package and each cut.

A typical manifest looks like:
```json
{
  "package": "stem_cuts",
  "duration_ms": 2100,
  "cuts": [
    {
      "index": 1,
      "start_ms": 120,
      "end_ms": 940,
      "duration_ms": 820,
      "file_name": "cut_001.wav"
    }
  ]
}
```

### Error responses
- `400 Bad Request`: empty file uploads, malformed audio, or invalid parameter types.
- `422 Unprocessable Entity`: the stem contained only silence with the chosen thresholds.

## Example workflow
1. Create a stem (e.g., `stem.wav`) and decide on your detection settings.
2. Send the request:
   ```bash
   curl -X POST http://localhost:8000/cuts \
     -F "file=@stem.wav" \
     -F "silence_threshold_dbfs=-35" \
     -F "min_silence_ms=250" \
     -F "padding_ms=80" \
     -F "target_peak_dbfs=-1.0" \
     -F "normalize=false" \
     --output cuts.zip
   ```
3. Inspect `manifest.json` inside `cuts.zip` to see the precise cut boundaries.
4. Import the WAV slices into your DAW or sampler.

## Testing the service
Run `pytest` to execute both unit and API-level regression tests. The suite covers:
- Silence detection edge cases (all silence vs. padded tone detection).
- Normalization behavior (keeping silence silent and reaching target peak on tone).
- Archive creation (presence and fidelity of manifest metadata).
- HTTP behaviors for success, empty uploads, and silent stems.
