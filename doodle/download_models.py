"""Download the weights this demo reads from models/. Skips the unused SDXL base UNet."""

import os
from pathlib import Path

from huggingface_hub import hf_hub_download, snapshot_download

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)
os.environ.setdefault("HF_HOME", str(ROOT / "cache" / "hf"))

hf_hub_download(
    repo_id="ByteDance/SDXL-Lightning",
    filename="sdxl_lightning_4step_unet.safetensors",
    local_dir=MODELS,
)
snapshot_download(
    repo_id="xinsir/controlnet-scribble-sdxl-1.0",
    local_dir=MODELS / "controlnet-scribble-sdxl",
)
snapshot_download(
    repo_id="madebyollin/sdxl-vae-fp16-fix",
    local_dir=MODELS / "sdxl-vae-fp16-fix",
)
snapshot_download(
    repo_id="openai/clip-vit-large-patch14",
    local_dir=MODELS / "clip-vit-large-patch14",
)
snapshot_download(
    repo_id="stabilityai/stable-diffusion-xl-base-1.0",
    local_dir=MODELS / "sdxl-base",
    allow_patterns=[
        "model_index.json",
        "scheduler/*",
        "text_encoder/config.json",
        "text_encoder/model.fp16.safetensors",
        "text_encoder_2/config.json",
        "text_encoder_2/model.fp16.safetensors",
        "tokenizer/*",
        "tokenizer_2/*",
        "unet/config.json",
        "vae/config.json",
    ],
)
print(f"models ready in {MODELS}")
