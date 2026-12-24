"""Two small networks that run on the processor: CLIP sorts photos, SegFormer labels pixels."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import requests
from PIL import Image

from ..config import ROOT, USER_AGENT

MODELS = ROOT / "data" / "models"
HUB = "https://huggingface.co/Xenova/{}/resolve/main/{}"
CLIP, SEGFORMER = "clip-vit-base-patch32", "segformer-b0-finetuned-ade-512-512"

# label: (prompt, use the photo's colours?)
SUBJECTS = {
    "風景": ("a wide landscape photograph of nature in daylight", True),
    "瀑布": ("a photograph of a waterfall in daylight", True),
    "山與懸崖": ("a photograph of mountains or cliffs in daylight", True),
    "空拍": ("an aerial photograph of a landscape", True),
    "地面近照": ("a close-up photograph of the ground, grass or soil", True),
    "岩石近照": ("a close-up photograph of rocks", True),
    "植物近照": ("a close-up photograph of a wild plant or flower", True),
    "雪景": ("a photograph of a landscape covered in snow in winter", False),
    "日落或夜景": ("a photograph of a sunset, dusk, night sky or northern lights", False),
    "黑白": ("a black and white photograph", False),
    "人物": ("a portrait photograph of people posing", False),
    "動物": ("a photograph of an animal or a bird", False),
    "室內": ("a photograph taken indoors, a room or museum objects", False),
    "建築或街道": ("a photograph of a building, house or street", False),
    "車輛": ("a photograph of a car, bus or aeroplane", False),
    "圖表或文件": ("a map, sign, painting, document or drawing", False),
}
GROUPS = {
    "grass": ("grass", "field"), "rock": ("rock",), "earth": ("earth", "land", "dirt track", "path"), "sand": ("sand",),
    "tree": ("tree",), "plant": ("plant", "flower"), "water": ("water", "river", "sea", "lake", "waterfall"),
    "mountain": ("mountain", "hill"), "sky": ("sky",), "people": ("person",),
}


def _file(model: str, name: str) -> Path:
    path = MODELS / model / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".partial")
        with requests.get(HUB.format(model, name), headers={"User-Agent": USER_AGENT}, timeout=60, stream=True) as reply:
            reply.raise_for_status()
            with open(partial, "wb") as handle:
                for block in reply.iter_content(1 << 20):
                    handle.write(block)
        partial.replace(path)
    return path


def _session(path: Path, threads: int = 6):
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = threads
    options.log_severity_level = 3
    return onnxruntime.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


@lru_cache(1)
def _clip():
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(_file(CLIP, "tokenizer.json"))).compile()
    text = _session(_file(CLIP, "onnx/text_model_quantized.onnx"))
    names = {i.name for i in text.get_inputs()}
    vectors = []
    for prompt, _ in SUBJECTS.values():
        ids = np.array([tokenizer.encode(prompt).ids], np.int64)
        feed = {"input_ids": ids, "attention_mask": np.ones_like(ids)}
        vectors.append(text.run(["text_embeds"], {k: v for k, v in feed.items() if k in names})[0][0])
    vectors = np.array(vectors)
    return _session(_file(CLIP, "onnx/vision_model_quantized.onnx")), vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def classify(images: list[Image.Image]) -> tuple[list[tuple[str, float]], np.ndarray]:
    """The best matching subject of every image with its probability, and one vector per image to compare them."""
    if not images:
        return [], np.zeros((0, 512), np.float32)
    vision, prompts = _clip()
    mean, std = np.array([0.48145466, 0.4578275, 0.40821073], np.float32), np.array([0.26862954, 0.26130258, 0.27577711], np.float32)
    results, seen = [], []
    for start in range(0, len(images), 16):
        batch = np.stack([(np.asarray(i.convert("RGB").resize((224, 224), Image.BICUBIC), np.float32) / 255 - mean) / std for i in images[start:start + 16]])
        vectors = vision.run(["image_embeds"], {"pixel_values": batch.transpose(0, 3, 1, 2)})[0]
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        seen.append(vectors)
        scores = 100 * vectors @ prompts.T
        scores = np.exp(scores - scores.max(1, keepdims=True))
        scores /= scores.sum(1, keepdims=True)
        results += [(list(SUBJECTS)[int(np.argmax(s))], float(s.max())) for s in scores]
    return results, np.concatenate(seen)


@lru_cache(1)
def _segformer():
    import json

    labels = json.loads(_file(SEGFORMER, "config.json").read_text("utf-8"))["id2label"]
    index = {name: [int(i) for i, label in labels.items() if label.split(",")[0].strip() in members] for name, members in GROUPS.items()}
    return _session(_file(SEGFORMER, "onnx/model.onnx"), threads=2), index


def segment(image: Image.Image) -> dict[str, np.ndarray]:
    """Boolean 128 x 128 masks of the pixels that clearly belong to each group."""
    network, index = _segformer()
    mean, std = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)
    pixels = (np.asarray(image.convert("RGB").resize((512, 512), Image.BILINEAR), np.float32) / 255 - mean) / std
    logits = network.run(None, {"pixel_values": pixels.transpose(2, 0, 1)[None]})[0][0]
    logits = np.exp(logits - logits.max(0))
    share = logits / logits.sum(0)
    return {name: share[ids].sum(0) > 0.6 for name, ids in index.items()}
