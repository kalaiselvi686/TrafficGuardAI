"""Road damage and pothole detection blueprint."""
import uuid
from pathlib import Path
from flask import Blueprint, current_app, request
from werkzeug.utils import secure_filename

from blueprints import api_response
from ml.road_damage_detector import analyze_road_damage

damage_bp = Blueprint("damage", __name__)


@damage_bp.route("/damage/detect", methods=["POST"])
def detect_road_damage():
    if "file" not in request.files:
        return api_response(
            success=False,
            message="No image provided. Upload a road image under form field 'file'.",
            status_code=400,
        )

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return api_response(success=False, message="Empty filename submitted.", status_code=400)

    safe_name = secure_filename(uploaded.filename)
    ext = Path(safe_name).suffix.lower().lstrip(".")
    cfg = current_app.config

    if ext not in cfg["ALLOWED_IMAGE_EXTENSIONS"]:
        allowed = sorted(cfg["ALLOWED_IMAGE_EXTENSIONS"])
        return api_response(
            success=False,
            message=f"Unsupported image extension '.{ext}'. Allowed: {allowed}.",
            status_code=415,
        )

    temp_dir = Path(cfg["TEMP_DIR"])
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / f"{uuid.uuid4().hex}_{safe_name}"

    try:
        uploaded.save(str(temp_path))
        result = analyze_road_damage(temp_path, config=current_app.extensions["service_config"])
        return api_response(
            success=True,
            message="Road damage analysis completed.",
            data=result,
            meta={"is_demo": result["is_demo"], "backend_used": result["backend_used"]},
        )
    except Exception as exc:
        return api_response(
            success=False,
            message=f"Road damage analysis failed: {exc}",
            status_code=500,
        )
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
