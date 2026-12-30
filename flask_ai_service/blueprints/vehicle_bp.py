"""Vehicle detection blueprint (accepts video or image upload)."""
import uuid
from pathlib import Path
from flask import Blueprint, current_app, request
from werkzeug.utils import secure_filename

from blueprints import api_response
from ml.vehicle_detector import analyze_vehicle_media

vehicle_bp = Blueprint("vehicle", __name__)


@vehicle_bp.route("/vehicles/detect", methods=["POST"])
def detect_vehicles():
    if "file" not in request.files:
        return api_response(
            success=False,
            message="No file provided. Upload a video or image under form field 'file'.",
            status_code=400,
        )

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return api_response(success=False, message="Empty filename submitted.", status_code=400)

    safe_name = secure_filename(uploaded.filename)
    ext = Path(safe_name).suffix.lower().lstrip(".")
    cfg = current_app.config

    is_video = ext in cfg["ALLOWED_VIDEO_EXTENSIONS"]
    is_image = ext in cfg["ALLOWED_IMAGE_EXTENSIONS"]
    if not (is_video or is_image):
        allowed = sorted(cfg["ALLOWED_IMAGE_EXTENSIONS"] | cfg["ALLOWED_VIDEO_EXTENSIONS"])
        return api_response(
            success=False,
            message=f"Unsupported file extension '.{ext}'. Allowed: {allowed}.",
            status_code=415,
        )

    temp_dir = Path(cfg["TEMP_DIR"])
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / f"{uuid.uuid4().hex}_{safe_name}"

    try:
        uploaded.save(str(temp_path))
        result = analyze_vehicle_media(temp_path, is_video=is_video, config=current_app.extensions["service_config"])
        return api_response(
            success=True,
            message="Vehicle detection analysis completed.",
            data=result,
            meta={"is_demo": result["is_demo"], "backend_used": result["backend_used"]},
        )
    except ValueError as exc:
        return api_response(success=False, message=str(exc), status_code=400)
    except Exception as exc:
        return api_response(
            success=False,
            message=f"Vehicle detection failed: {exc}",
            status_code=500,
        )
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
