# VocalSnip v2

VocalSnip v2 is a FastAPI microservice that ingests an audio stem and returns a zip archive containing non-silent cuts and a
manifest. The service is designed to quickly harvest usable phrases (for example, vocal hooks) into rough sample packs with
configurable detection thresholds and normalization.

## What’s new in v2
- Expanded request parameter coverage and environment defaults for silence detection and padding.
- More robust error handling for empty uploads and totally silent stems.
- Stronger automated test suite that exercises the API surface and archive generation.
- Updated documentation with end-to-end examples and manifest references.

## Quickstart
1. Install system dependency (ffmpeg is required by pydub):
   ```bash
   sudo apt-get update && sudo apt-get install -y ffmpeg
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the API:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
4. Open the interactive docs at http://localhost:8000/docs and try the `/cuts` endpoint.

### Configuration (env vars)
- `SILENCE_THRESHOLD_DBFS` (default `-40`): loudness threshold in dBFS below which audio is considered silence.
- `MIN_SILENCE_MS` (default `750`): minimum silence duration (ms) to split on.
- `PADDING_MS` (default `120`): extra audio to include before and after each detected region.
- `TARGET_PEAK_DBFS` (default `-1.0`): target peak level used for normalization.
- `NORMALIZE` (default `true`): when `false`, disables gain/normalization entirely.

### Request schema (v2)
```
POST /cuts
Content-Type: multipart/form-data

form-data:
  file: audio file (wav, mp3, etc.)
  silence_threshold_dbfs: optional override of the silence threshold (int)
  min_silence_ms: optional override for minimum silence duration (int)
  padding_ms: optional padding around detected segments (int)
  target_peak_dbfs: optional override for normalization target (float)
  normalize: optional boolean; when false, no gain is applied
```

### Response contract
- **Success (200):** `application/zip` attachment with:
  - `cut_###.wav` files for each detected region
  - `manifest.json` describing the cuts and package metadata (see example below)
- **Validation (400):** empty uploads or unreadable audio
- **No content (422):** stems that contain only silence with the chosen thresholds

Example manifest:
```json
{
  "package": "example_cuts",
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

## Testing
Run the full suite, which now includes API regression scenarios and manifest assertions:
```
pytest
```

## Docker
```
docker build -t vocalsnip .
docker run -p 8000:8000 -e NORMALIZE=false vocalsnip
```

## Additional docs
- [VocalSnip v2 usage guide](docs/version-2.md)
