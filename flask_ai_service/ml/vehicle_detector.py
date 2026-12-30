"""Vehicle detection module supporting OpenCV DNN (MobileNet-SSD), YOLOv8, and demo fallback.

If pretrained model weights are unavailable, this module gracefully runs a
clearly labeled DEMONSTRATION MODE so the end-to-end upload, annotation, and
counting pipeline still functions without claiming genuine AI detection.
"""
import base64
import io
import logging
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

# Optional OpenCV import
try:
    import cv2  # type: ignore
    CV2_AVAILABLE = True
except ImportError:
    cv2 = None  # type: ignore
    CV2_AVAILABLE = False

MOBILENET_CLASSES = [
    "background", "aeroplane", "bicycle", "bird", "boat",
    "bottle", "bus", "car", "cat", "chair", "cow", "diningtable",
    "dog", "horse", "motorbike", "person", "pottedplant", "sheep",
    "sofa", "train", "tvmonitor",
]
MOBILENET_VEHICLE_MAP = {
    "car": "car",
    "bus": "bus",
    "motorbike": "bike",
    "bicycle": "bike",
    "train": "truck",
}

YOLO_VEHICLE_MAP = {
    2: "car",
    3: "bike",
    1: "bike",
    5: "bus",
    7: "truck",
}

CLASS_COLORS_RGB = {
    "car": (56, 189, 248),    # cyan-blue
    "bike": (52, 211, 153),   # emerald
    "bus": (251, 191, 36),    # amber
    "truck": (244, 114, 182), # pink
}


def _encode_image_b64(img_pil: Image.Image) -> str:
    buf = io.BytesIO()
    img_pil.convert("RGB").save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _draw_banner(draw: ImageDraw.ImageDraw, width: int, text: str, is_demo: bool) -> None:
    bg = (180, 83, 9, 230) if is_demo else (15, 118, 110, 230)
    bar_h = max(28, int(width * 0.036))
    bar_h = min(bar_h, 46)
    draw.rectangle([0, 0, width, bar_h], fill=bg)
    draw.text((12, max(6, (bar_h - 14) // 2)), text, fill=(255, 255, 255))


def _annotate_pil(
    img_pil: Image.Image,
    detections: list[dict],
    banner_text: str,
    is_demo: bool,
) -> str:
    out = img_pil.convert("RGB").copy()
    draw = ImageDraw.Draw(out, "RGBA")
    w, h = out.size

    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        label = det["label"]
        score = det.get("confidence", 0.0)
        color = CLASS_COLORS_RGB.get(label, (96, 165, 250))
        draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
        tag = f"{label.upper()} {int(score * 100)}%"
        tag_y = max(0, y1 - 18)
        draw.rectangle([x1, tag_y, x1 + max(84, len(tag) * 7), tag_y + 18], fill=color)
        draw.text((x1 + 4, tag_y + 3), tag, fill=(10, 15, 30))

    _draw_banner(draw, w, banner_text, is_demo)
    return _encode_image_b64(out)


def _extract_keyframe_and_frames_video(file_path: Path, max_frames: int = 8) -> tuple[list[Image.Image], dict]:
    """Read sampled frames from a video file using OpenCV."""
    if not CV2_AVAILABLE:
        return [], {
            "frames_sampled": 0,
            "total_frames": 0,
            "fps": 0.0,
            "opencv_available": False,
        }

    cap = cv2.VideoCapture(str(file_path))
    if not cap.isOpened():
        raise ValueError("Could not open the uploaded video file. Verify format and codec.")

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    step = max(1, total_frames // max_frames) if total_frames > max_frames else 1

    frames: list[Image.Image] = []
    idx = 0
    while len(frames) < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        if idx % step == 0:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # Resize very large frames for fast inference and payload size
            pil_img = Image.fromarray(rgb)
            if pil_img.width > 960:
                new_h = int(pil_img.height * (960 / pil_img.width))
                pil_img = pil_img.resize((960, new_h), Image.Resampling.LANCZOS)
            frames.append(pil_img)
        idx += 1
    cap.release()

    return frames, {
        "frames_sampled": len(frames),
        "total_frames": total_frames or idx,
        "fps": round(fps, 2),
        "opencv_available": True,
    }


def _detect_with_mobilenet_ssd(
    frame_pil: Image.Image, prototxt: Path, caffemodel: Path, conf_threshold: float = 0.45
) -> list[dict]:
    net = cv2.dnn.readNetFromCaffe(str(prototxt), str(caffemodel))
    rgb = np.array(frame_pil.convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    h, w = bgr.shape[:2]

    blob = cv2.dnn.blobFromImage(cv2.resize(bgr, (300, 300)), 0.007843, (300, 300), 127.5)
    net.setInput(blob)
    preds = net.forward()

    detections = []
    for i in range(preds.shape[2]):
        confidence = float(preds[0, 0, i, 2])
        if confidence < conf_threshold:
            continue
        cls_id = int(preds[0, 0, i, 1])
        if 0 <= cls_id < len(MOBILENET_CLASSES):
            raw_label = MOBILENET_CLASSES[cls_id]
            mapped = MOBILENET_VEHICLE_MAP.get(raw_label)
            if mapped:
                box = preds[0, 0, i, 3:7] * np.array([w, h, w, h])
                x1, y1, x2, y2 = [int(max(0, v)) for v in box]
                x2, y2 = min(w - 1, x2), min(h - 1, y2)
                if x2 > x1 + 8 and y2 > y1 + 8:
                    detections.append({
                        "label": mapped,
                        "confidence": round(confidence, 3),
                        "bbox": [x1, y1, x2, y2],
                    })
    return detections


def _detect_with_yolo(frame_pil: Image.Image, model_path: Path) -> list[dict]:
    from ultralytics import YOLO  # type: ignore

    model = YOLO(str(model_path))
    results = model.predict(source=np.array(frame_pil.convert("RGB")), verbose=False, conf=0.35)
    detections = []
    for r in results:
        for box in r.boxes:
            cls_id = int(box.cls[0])
            mapped = YOLO_VEHICLE_MAP.get(cls_id)
            if mapped:
                x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                detections.append({
                    "label": mapped,
                    "confidence": round(float(box.conf[0]), 3),
                    "bbox": [x1, y1, x2, y2],
                })
    return detections


def _classify_box_by_geometry(w: int, h: int, img_area: int) -> str:
    """Simple aspect-ratio & area heuristic used ONLY in demonstration mode."""
    area_ratio = (w * h) / max(img_area, 1)
    aspect = w / max(h, 1)
    if area_ratio > 0.095:
        return "bus" if aspect > 1.35 else "truck"
    if area_ratio > 0.055 and aspect > 1.8:
        return "truck"
    if area_ratio < 0.018 and aspect < 1.15:
        return "bike"
    return "car"


def _detect_demo_fallback(frames: list[Image.Image]) -> tuple[list[dict], Image.Image, str]:
    """Demonstration-mode blob/contour analysis (NOT genuine pretrained AI detection)."""
    if not frames:
        # Placeholder image when OpenCV couldn't decode video frames
        placeholder = Image.new("RGB", (800, 450), color=(15, 23, 42))
        draw = ImageDraw.Draw(placeholder)
        draw.rectangle([24, 60, 776, 420], outline=(56, 189, 248), width=2)
        draw.text((48, 120), "DEMO FALLBACK — Video decoded without OpenCV", fill=(251, 191, 36))
        draw.text((48, 155), "Install opencv-python-headless and add MobileNet-SSD / YOLOv8 weights", fill=(203, 213, 225))
        draw.text((48, 185), "in flask_ai_service/models/ for genuine pretrained vehicle detection.", fill=(203, 213, 225))
        return [], placeholder, "pillow_placeholder_demo"

    primary = frames[min(len(frames) // 2, len(frames) - 1)]
    w, h = primary.size
    img_area = w * h
    detections: list[dict] = []

    if CV2_AVAILABLE:
        rgb = np.array(primary.convert("RGB"))
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

        if len(frames) >= 2:
            # Frame-difference motion region heuristic across sampled frames
            prev_rgb = np.array(frames[0].resize((w, h)).convert("RGB"))
            prev_gray = cv2.cvtColor(prev_rgb, cv2.COLOR_RGB2GRAY)
            diff = cv2.absdiff(gray, prev_gray)
            blur = cv2.GaussianBlur(diff, (5, 5), 0)
            _, thresh = cv2.threshold(blur, 22, 255, cv2.THRESH_BINARY)
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 7))
            dilated = cv2.dilate(thresh, kernel, iterations=2)
            contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            method = "opencv_motion_contour_demo"
        else:
            # Single-image edge contour heuristic
            blur = cv2.GaussianBlur(gray, (5, 5), 0)
            edges = cv2.Canny(blur, 60, 160)
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 7))
            closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
            contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            method = "opencv_edge_contour_demo"

        min_area = img_area * 0.008
        max_area = img_area * 0.35
        candidates = []
        for cnt in contours:
            x, y, cw, ch = cv2.boundingRect(cnt)
            area = cw * ch
            if min_area <= area <= max_area and y > h * 0.12:
                candidates.append((area, x, y, cw, ch))
        candidates.sort(reverse=True)
        for area, x, y, cw, ch in candidates[:12]:
            label = _classify_box_by_geometry(cw, ch, img_area)
            score = min(0.79, round(0.42 + (area / max_area) * 0.35, 3))
            detections.append({
                "label": label,
                "confidence": score,
                "bbox": [int(x), int(y), int(x + cw), int(y + ch)],
            })
    else:
        # Pure NumPy/Pillow grid variance fallback when OpenCV is not installed
        arr = np.asarray(primary.convert("L"), dtype=np.float32)
        rows, cols = 4, 5
        cell_h, cell_w = h // rows, w // cols
        variances = []
        for r in range(1, rows):  # skip top sky strip
            for c in range(cols):
                patch = arr[r * cell_h:(r + 1) * cell_h, c * cell_w:(c + 1) * cell_w]
                variances.append((float(patch.std()), r, c))
        variances.sort(reverse=True)
        threshold = max(28.0, float(np.median([v[0] for v in variances])) * 1.15)
        for std_val, r, c in variances[:6]:
            if std_val >= threshold:
                x1 = c * cell_w + 8
                y1 = r * cell_h + 8
                x2 = (c + 1) * cell_w - 8
                y2 = (r + 1) * cell_h - 8
                label = "car" if (r + c) % 3 != 0 else ("bike" if r == 3 else "bus")
                detections.append({
                    "label": label,
                    "confidence": round(min(0.68, 0.38 + std_val / 220.0), 3),
                    "bbox": [int(x1), int(y1), int(x2), int(y2)],
                })
        method = "pillow_texture_grid_demo"

    return detections, primary, method


def analyze_vehicle_media(file_path: Path, is_video: bool, config: Any) -> dict:
    """Run vehicle detection on an uploaded image or video file."""
    if is_video:
        frames, video_meta = _extract_keyframe_and_frames_video(file_path, max_frames=8)
    else:
        img = Image.open(file_path).convert("RGB")
        if img.width > 960:
            new_h = int(img.height * (960 / img.width))
            img = img.resize((960, new_h), Image.Resampling.LANCZOS)
        frames = [img]
        video_meta = {
            "frames_sampled": 1,
            "total_frames": 1,
            "fps": 0.0,
            "opencv_available": CV2_AVAILABLE,
        }

    is_demo = True
    backend_used = "demo_fallback"
    detections: list[dict] = []
    chosen_frame: Image.Image | None = frames[0] if frames else None
    notice = ""

    # 1. Try YOLOv8 if model file and package exist
    if frames and config.VEHICLE_YOLO_PATH.exists():
        try:
            chosen_frame = frames[len(frames) // 2]
            detections = _detect_with_yolo(chosen_frame, config.VEHICLE_YOLO_PATH)
            is_demo = False
            backend_used = "pretrained_yolov8"
            notice = "Pretrained YOLOv8 model inference completed."
        except Exception as exc:
            logger.warning("YOLOv8 inference failed, trying fallback: %s", exc)

    # 2. Try OpenCV DNN MobileNet-SSD if weights and cv2 exist
    if (
        is_demo
        and frames
        and CV2_AVAILABLE
        and config.VEHICLE_PROTOTXT_PATH.exists()
        and config.VEHICLE_CAFFEMODEL_PATH.exists()
    ):
        try:
            chosen_frame = frames[len(frames) // 2]
            detections = _detect_with_mobilenet_ssd(
                chosen_frame,
                config.VEHICLE_PROTOTXT_PATH,
                config.VEHICLE_CAFFEMODEL_PATH,
            )
            is_demo = False
            backend_used = "pretrained_mobilenet_ssd"
            notice = "Pretrained OpenCV DNN MobileNet-SSD inference completed."
        except Exception as exc:
            logger.warning("MobileNet-SSD inference failed, using demo fallback: %s", exc)

    # 3. Honest demonstration fallback
    if is_demo:
        detections, chosen_frame, backend_used = _detect_demo_fallback(frames)
        cv_note = "" if CV2_AVAILABLE else " (OpenCV not installed in this environment; using Pillow fallback.)"
        notice = (
            "DEMONSTRATION MODE: Pretrained vehicle detection weights (MobileNet-SSD / YOLOv8) "
            "were not found in flask_ai_service/models/. Displayed boxes and counts come from "
            "heuristic region analysis and are NOT genuine pretrained AI detection." + cv_note
        )

    counts = {"car": 0, "bike": 0, "bus": 0, "truck": 0}
    for d in detections:
        if d["label"] in counts:
            counts[d["label"]] += 1
    total_vehicles = sum(counts.values())

    banner = (
        f"DEMO MODE (NOT AI WEIGHTS) | Detected Regions: {total_vehicles}"
        if is_demo
        else f"AI VEHICLE DETECTION ({backend_used}) | Total Vehicles: {total_vehicles}"
    )
    annotated_b64 = _annotate_pil(chosen_frame, detections, banner, is_demo)

    # Estimate simple density category from keyframe count
    density = "High" if total_vehicles >= 8 else "Medium" if total_vehicles >= 4 else "Low"

    return {
        "counts": counts,
        "total_vehicles": total_vehicles,
        "estimated_density": density,
        "detections": detections,
        "is_demo": is_demo,
        "backend_used": backend_used,
        "opencv_available": CV2_AVAILABLE,
        "notice": notice,
        "video_meta": video_meta,
        "media_type": "video" if is_video else "image",
        "annotated_image_b64": annotated_b64,
    }
