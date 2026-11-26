import os, uuid, shutil, subprocess
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

ROOT = Path(__file__).parent
WORK = ROOT / "work"
WORK.mkdir(exist_ok=True)
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(90 * 1024 * 1024)))
app = FastAPI(title="Penghilang Musik Video")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")

@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}

@app.get("/manifest.webmanifest", include_in_schema=False)
def manifest():
    return FileResponse(ROOT / "static" / "manifest.webmanifest",
                        media_type="application/manifest+json",
                        headers={"Cache-Control": "no-cache"})

@app.get("/sw.js", include_in_schema=False)
def service_worker():
    return FileResponse(ROOT / "static" / "sw.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})

def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-3000:])

@app.post("/process")
async def process_video(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith((".mp4", ".mov", ".mkv", ".webm")):
        raise HTTPException(400, "Format video harus MP4, MOV, MKV, atau WEBM.")
    job = WORK / str(uuid.uuid4())
    job.mkdir()
    src = job / ("input" + Path(file.filename).suffix.lower())
    audio = job / "audio.wav"
    out = job / "hasil_tanpa_musik.mp4"
    try:
        with src.open("wb") as f:
            size = 0
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, f"Ukuran video maksimum {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
                f.write(chunk)
        # Extract audio as PCM for Demucs
        run(["ffmpeg", "-y", "-i", str(src), "-vn", "-ac", "2", "-ar", "44100", str(audio)])
        # Separate vocals from accompaniment using the Demucs model
        run(["python", "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "-o", str(job / "separated"), str(audio)])
        vocal = job / "separated" / "htdemucs" / "audio" / "vocals.wav"
        if not vocal.exists():
            raise RuntimeError("File suara narasi hasil pemisahan tidak ditemukan.")
        # Keep original video; replace audio with separated vocal track
        run(["ffmpeg", "-y", "-i", str(src), "-i", str(vocal), "-map", "0:v:0", "-map", "1:a:0",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)])
        return FileResponse(out, media_type="video/mp4", filename="video_tanpa_musik.mp4",
                            background=BackgroundTask(shutil.rmtree, job, ignore_errors=True))
    except HTTPException:
        shutil.rmtree(job, ignore_errors=True)
        raise
    except RuntimeError as e:
        shutil.rmtree(job, ignore_errors=True)
        raise HTTPException(500, "Proses gagal. Pastikan video memiliki audio. Detail: " + str(e)[-1200:])
    except Exception:
        shutil.rmtree(job, ignore_errors=True)
        raise HTTPException(500, "Terjadi kesalahan saat memproses video.")
