"""Booth web server: draw on a canvas, get a styled painting from the local Radeon in under a second."""

import base64
import io
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel

from engine import CLIP_CONFIDENT, STYLES, Engine, pick_device, scribble_map
from gpu import GpuMonitor
from labels import LABELS

FREE = "free"

ROOT = Path(__file__).parent

state = {}


@asynccontextmanager
async def lifespan(app):
    engine = Engine(pick_device())
    print(f"engine on {engine.device_name} (pci bus {engine.pci_bus}); warming up...", flush=True)
    print("warmup seconds per style:", engine.warmup(), flush=True)
    monitor = GpuMonitor(engine.pci_bus)
    monitor.start()
    state.update(engine=engine, monitor=monitor, count=0, recent=deque(maxlen=20))
    print("ready", flush=True)
    yield


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


class GenerateRequest(BaseModel):
    sketch: str
    style: str
    seed: int
    subject: str | None = None  # a LABELS key or FREE once the visitor picks; None lets CLIP decide


def decode_data_url(data_url):
    raw = base64.b64decode(data_url.split(",", 1)[1])
    image = Image.open(io.BytesIO(raw))
    if image.mode == "RGBA":
        flat = Image.new("RGB", image.size, "white")
        flat.paste(image, mask=image.getchannel("A"))
        return flat
    return image.convert("RGB")


def jpeg_bytes(image, quality=90):
    buf = io.BytesIO()
    image.save(buf, "JPEG", quality=quality)
    return buf.getvalue()


@app.get("/", response_class=HTMLResponse)
def index():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/options")
def options():
    engine = state["engine"]
    return {
        "device": engine.device_name,
        "styles": [{"key": k, "label": v[0]} for k, v in STYLES.items()],
    }


@app.post("/api/generate")
def generate(req: GenerateRequest):
    if req.style not in STYLES or req.subject not in (None, FREE, *LABELS):
        raise HTTPException(400, "unknown style or subject")
    sketch = decode_data_url(req.sketch)
    control = scribble_map(sketch)
    if control is None:
        raise HTTPException(400, "empty canvas")
    engine = state["engine"]
    guesses = engine.classify(sketch)
    if req.subject is None:
        top, prob = guesses[0]
        subject = top if prob >= CLIP_CONFIDENT else FREE
    else:
        subject = req.subject
    art, seconds = engine.generate(control, None if subject == FREE else subject, req.style, req.seed)
    state["count"] += 1
    state["recent"].append(seconds)
    return {
        "seconds": round(seconds, 3),
        "image": "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes(art)).decode(),
        "guesses": [{"key": k, "label": LABELS[k], "prob": round(p, 3)} for k, p in guesses],
        "subject": subject,
        "subject_label": LABELS.get(subject, "自由发挥"),
    }


@app.get("/api/gpu")
def gpu():
    recent = state["recent"]
    return {
        **state["monitor"].snapshot(),
        "count": state["count"],
        "last_s": recent[-1] if recent else None,
        "avg_s": sum(recent) / len(recent) if recent else None,
    }
