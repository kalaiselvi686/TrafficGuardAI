"""Road damage & pothole detection module.

Supports an optional pretrained ONNX model via OpenCV DNN (`road_damage_best.onnx`).
When pretrained weights are unavailable, performs dark-region / texture-variance
visual analysis that is EXPLICITLY labeled as DEMONSTRATION ANALYSIS (not AI).
"""
import base64
import io
import logging
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)

try:
    import cv2  # type: ignore
    CV2_AVAILABLE = True
except ImportError:
    cv2 = None  # type: ignore
    CV2_AVAILABLE = False


def _encode_image_b64(img_pil: Image.Image) -> str:
    buf = io.BytesIO()
    img_pil.convert("RGB").save(buf, format="JPEG", quality=86)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _severity_from_ratio(area_ratio: float) -> str:
    if area_ratio >= 0.06:
        return "Severe"
    if area_ratio >= 0.025:
        return "Moderate"
    return "Minor"


def _detect_with_onnx(img_pil: Image.Image, model_path: Path) -> list[dict]:
    """Run ONNX object detector if compatible weights exist (generic YOLO-style output)."""
    net = cv2.dnn.readNetFromONNX(str(model_path))
    rgb = np.array(img_pil.convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    h, w = bgr.shape[:2]

    blob = cv2.dnn.blobFromImage(bgr, 1 / 255.0, (640, 640), swapRB=True, crop=False)
    net.setInput(blob)
    outputs = net.forward()
    if outputs.ndim == 3:
        preds = outputs[0]
        if preds.shape[0] < preds.shape[1]:
            preds = preds.T
    else:
        return []

    class_names = ["longitudinal_crack", "transverse_crack", "alligator_crack", "pothole"]
    detections = []
    for row in preds:
        if len(row) < 6:
            continue
        scores = row[4:]
        cls_id = int(np.argmax(scores))
        conf = float(scores[cls_id])
        if conf < 0.35:
            continue
        cx, cy, bw, bh = row[0] * w / 640, row[1] * h / 640, row[2] * w / 640, row[3] * h / 640
        x1 = int(max(0, cx - bw / 2))
        y1 = int(max(0, cy - bh / 2))
        x2 = int(min(w - 1, cx + bw / 2))
        y2 = int(min(h - 1, cy + bh / 2))
        area_ratio = ((x2 - x1) * (y2 - y1)) / max(w * h, 1)
        label = class_names[cls_id] if cls_id < len(class_names) else "road_damage"
        detections.append({
            "type": label,
            "severity": _severity_from_ratio(area_ratio),
            "confidence": round(conf, 3),
            "bbox": [x1, y1, x2, y2],
            "area_percent": round(area_ratio * 100, 2),
        })
    return detections[:15]


def _detect_demo_analysis(img_pil: Image.Image) -> tuple[list[dict], str]:
    """Texture/dark-patch contour visual heuristic ONLY for demonstration mode."""
    rgb = np.array(img_pil.convert("RGB"))
    h, w = rgb.shape[:2]
    img_area = h * w
    findings: list[dict] = []

    if CV2_AVAILABLE:
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        # Focus on lower 75% of image (typical road surface region)
        road_mask = np.zeros_like(gray)
        road_top = int(h * 0.25)
        road_mask[road_top:, :] = 255

        blur = cv2.GaussianBlur(gray, (7, 7), 0)
        adaptive = cv2.adaptiveThreshold(
            blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 9
        )
        adaptive = cv2.bitwise_and(adaptive, road_mask)

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        cleaned = cv2.morphologyEx(adaptive, cv2.MORPH_CLOSE, kernel, iterations=2)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel, iterations=1)

        contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        candidates = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if img_area * 0.004 <= area <= img_area * 0.22:
                x, y, cw, ch = cv2.boundingRect(cnt)
                roi = gray[y:y + ch, x:x + cw]
                # Compare darkness/contrast against overall road median
                contrast = float(roi.std())
                if contrast >= 16.0:
                    candidates.append((area, contrast, x, y, cw, ch))

        candidates.sort(reverse=True)
        for area, contrast, x, y, cw, ch in candidates[:8]:
            ratio = (cw * ch) / max(img_area, 1)
            aspect = cw / max(ch, 1)
            damage_type = "surface_crack_candidate" if aspect > 2.6 or aspect < 0.38 else "pothole_candidate"
            score = round(min(0.76, 0.35 + (contrast / 160.0)), 3)
            findings.append({
                "type": damage_type,
                "severity": _severity_from_ratio(ratio),
                "confidence": score,
                "bbox": [int(x), int(y), int(x + cw), int(y + ch)],
                "area_percent": round(ratio * 100, 2),
            })
        backend = "opencv_texture_demo_analysis"
    else:
        # Pure NumPy dark-patch + local variance scan when OpenCV is unavailable
        gray = np.asarray(img_pil.convert("L"), dtype=np.float32)
        road_median = float(np.median(gray[int(h * 0.30):, :]))
        rows, cols = 6, 6
        cell_h, cell_w = h // rows, w // cols
        candidates = []
        for r in range(2, rows):
            for c in range(cols):
                patch = gray[r * cell_h:(r + 1) * cell_h, c * cell_w:(c + 1) * cell_w]
                darkness_gap = road_median - float(patch.mean())
                std_val = float(patch.std())
                if std_val > 22.0 and darkness_gap > 10.0:
                    score_rank = std_val + darkness_gap
                    candidates.append((score_rank, r, c, std_val))
        candidates.sort(reverse=True)
        for _, r, c, std_val in candidates[:5]:
            x1, y1 = c * cell_w + 4, r * cell_h + 4
            x2, y2 = (c + 1) * cell_w - 4, (r + 1) * cell_h - 4
            ratio = ((x2 - x1) * (y2 - y1)) / max(img_area, 1)
            findings.append({
                "type": "pothole_candidate",
                "severity": _severity_from_ratio(ratio),
                "confidence": round(min(0.72, 0.36 + std_val / 180.0), 3),
                "bbox": [int(x1), int(y1), int(x2), int(y2)],
                "area_percent": round(ratio * 100, 2),
            })
        backend = "pillow_numpy_demo_analysis"

    return findings, backend


def analyze_road_damage(file_path: Path, config: Any) -> dict:
    """Inspect a road photograph and return annotated damage regions."""
    img = Image.open(file_path).convert("RGB")
    if img.width > 960:
        new_h = int(img.height * (960 / img.width))
        img = img.resize((960, new_h), Image.Resampling.LANCZOS)

    is_demo = True
    backend_used = "demo_fallback"
    findings: list[dict] = []

    if CV2_AVAILABLE and config.ROAD_DAMAGE_MODEL_PATH.exists():
        try:
            findings = _detect_with_onnx(img, config.ROAD_DAMAGE_MODEL_PATH)
            is_demo = False
            backend_used = "pretrained_onnx_rdd"
        except Exception as exc:
            logger.warning("ONNX road damage model failed, using demo fallback: %s", exc)

    if is_demo:
        findings, backend_used = _detect_demo_analysis(img)

    total_area_pct = round(min(100.0, sum(f["area_percent"] for f in findings)), 2)
    severities = [f["severity"] for f in findings]
    if "Severe" in severities:
        overall_severity = "Severe"
    elif "Moderate" in severities:
        overall_severity = "Moderate"
    elif findings:
        overall_severity = "Minor"
    else:
        overall_severity = "None Detected"

    # Annotate image
    out = img.copy()
    draw = ImageDraw.Draw(out, "RGBA")
    w, h = out.size
    sev_colors = {
        "Severe": (239, 68, 68),
        "Moderate": (245, 158, 11),
        "Minor": (56, 189, 248),
    }

    for idx, f in enumerate(findings, start=1):
        x1, y1, x2, y2 = f["bbox"]
        col = sev_colors.get(f["severity"], (56, 189, 248))
        draw.rectangle([x1, y1, x2, y2], outline=col, width=3, fill=(*col, 42))
        tag = f"#{idx} {f['severity'].upper()} ({int(f['confidence'] * 100)}%)"
        ty = max(0, y1 - 18)
        draw.rectangle([x1, ty, x1 + max(120, len(tag) * 7), ty + 18], fill=col)
        draw.text((x1 + 4, ty + 3), tag, fill=(10, 15, 30))

    bar_h = min(46, max(28, int(w * 0.036)))
    banner_bg = (180, 83, 9, 235) if is_demo else (15, 118, 110, 235)
    banner_txt = (
        f"DEMONSTRATION ANALYSIS (NOT PRETRAINED AI) | Candidates: {len(findings)}"
        if is_demo
        else f"PRETRAINED ONNX ROAD DAMAGE AI | Findings: {len(findings)}"
    )
    draw.rectangle([0, 0, w, bar_h], fill=banner_bg)
    draw.text((12, max(6, (bar_h - 14) // 2)), banner_txt, fill=(255, 255, 255))

    notice = (
        "DEMONSTRATION ANALYSIS — NOT GENUINE AI DETECTION: Pretrained road damage model "
        "weights (road_damage_best.onnx) were not found in flask_ai_service/models/. "
        "Highlighted regions reflect dark-patch/texture contrast heuristics for UI demonstration only."
        if is_demo
        else "Pretrained ONNX road damage model inference completed successfully."
    )

    recommendation = {
        "Severe": "Dispatch road maintenance crew promptly. Place warning cones and reduce lane speed.",
        "Moderate": "Schedule asphalt patch repair within 7 days. Log location on traffic hazard map.",
        "Minor": "Monitor during routine road inspection.",
        "None Detected": "No significant surface defects flagged by this scan.",
    }[overall_severity]

    return {
        "findings": findings,
        "damage_count": len(findings),
        "overall_severity": overall_severity,
        "estimated_area_percent": total_area_pct,
        "recommendation": recommendation,
        "is_demo": is_demo,
        "backend_used": backend_used,
        "opencv_available": CV2_AVAILABLE,
        "notice": notice,
        "annotated_image_b64": _encode_image_b64(out),
    }
