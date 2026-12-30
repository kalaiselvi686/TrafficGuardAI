"""Application factory and entrypoint for TrafficGuard AI Flask Microservice."""
import logging
from flask import Flask
from flask_cors import CORS

from config import Config
from blueprints import api_response
from blueprints.health_bp import health_bp
from blueprints.traffic_bp import traffic_bp
from blueprints.vehicle_bp import vehicle_bp
from blueprints.damage_bp import damage_bp
from blueprints.signal_bp import signal_bp
from blueprints.emergency_bp import emergency_bp
from ml.model_loader import ModelRegistry


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    CORS(app, resources={r"/api/*": {"origins": config_class.ALLOWED_ORIGINS}})

    # Attach config object & safely initialize model registry
    registry = ModelRegistry(config_class)
    registry.load_all()
    app.extensions["model_registry"] = registry
    app.extensions["service_config"] = config_class

    # Register modular blueprints
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(traffic_bp, url_prefix="/api")
    app.register_blueprint(vehicle_bp, url_prefix="/api")
    app.register_blueprint(damage_bp, url_prefix="/api")
    app.register_blueprint(signal_bp, url_prefix="/api")
    app.register_blueprint(emergency_bp, url_prefix="/api")

    @app.route("/", methods=["GET"])
    def root_index():
        return api_response(
            success=True,
            message="TrafficGuard AI Flask Microservice is online.",
            data={
                "endpoints": [
                    "GET  /api/health",
                    "POST /api/traffic/predict",
                    "GET  /api/traffic/metrics",
                    "POST /api/vehicles/detect",
                    "POST /api/damage/detect",
                    "POST /api/signals/recommend",
                    "POST /api/emergency/route",
                ]
            },
        )

    @app.errorhandler(400)
    def handle_400(err):
        return api_response(success=False, message="Bad request.", status_code=400)

    @app.errorhandler(404)
    def handle_404(err):
        return api_response(success=False, message="API endpoint not found.", status_code=404)

    @app.errorhandler(405)
    def handle_405(err):
        return api_response(success=False, message="HTTP method not allowed.", status_code=405)

    @app.errorhandler(413)
    def handle_413(err):
        max_mb = int(app.config["MAX_CONTENT_LENGTH"] / (1024 * 1024))
        return api_response(
            success=False,
            message=f"Uploaded file exceeds maximum allowed size ({max_mb} MB).",
            status_code=413,
        )

    @app.errorhandler(500)
    def handle_500(err):
        return api_response(success=False, message="Internal microservice error.", status_code=500)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG)
