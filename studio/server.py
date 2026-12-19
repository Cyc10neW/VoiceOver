from __future__ import annotations
import os, shutil, uuid
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

ROOT = Path(os.environ.get("VOICEOVER_STUDIO_DATA", ".data/studio")).resolve()
UPLOADS = ROOT / "temporary_uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="VoiceOver Studio", version="0.1.0")

@app.get("/health")
def health():
    return {"status": "ok", "training": "not_configured"}

@app.get("/", response_class=HTMLResponse)
def home():
    return (Path(__file__).parent / "index.html").read_text(encoding="utf-8")

@app.post("/api/upload")
async def upload_recording(file: UploadFile = File(...)):
    suffix = Path(file.filename or "recording.wav").suffix.lower()
    if suffix not in {".wav", ".mp3", ".flac", ".m4a", ".ogg"}:
        raise HTTPException(400, "Choose a supported audio recording.")
    job_id = uuid.uuid4().hex
    destination = UPLOADS / f"{job_id}{suffix}"
    size = 0
    try:
        with destination.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > 250 * 1024 * 1024:
                    raise HTTPException(413, "Recording is larger than the 250 MB limit.")
                out.write(chunk)
        return {"job_id": job_id, "filename": Path(file.filename).name,
                "size_bytes": size,
                "message": "Upload received temporarily. Connect a training service to process it."}
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

@app.delete("/api/uploads/{job_id}")
def delete_upload(job_id: str):
    if not job_id.isalnum() or len(job_id) != 32:
        raise HTTPException(400, "Invalid upload ID.")
    matches = list(UPLOADS.glob(job_id + ".*"))
    for path in matches: path.unlink(missing_ok=True)
    return {"deleted": bool(matches)}

def main():
    import uvicorn
    uvicorn.run("studio.server:app", host="127.0.0.1", port=8765, reload=False)

if __name__ == "__main__": main()
