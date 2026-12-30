# Optional Pretrained Computer Vision Weights

This folder stores:
1. **Trained Scikit-learn Traffic Congestion Model (generated automatically by `ml/train_traffic_model.py`)**:
   - `traffic_rf_model.joblib`
   - `traffic_encoders.joblib`
   - `traffic_metrics.json`

2. **Optional Pretrained Vehicle Detection Weights** (not bundled in Git due to file size):
   - **Option A — OpenCV DNN MobileNet-SSD (Caffe)**:
     Place both files in this folder:
     - `MobileNetSSD_deploy.prototxt`
     - `MobileNetSSD_deploy.caffemodel`
   - **Option B — Ultralytics YOLOv8** (requires `pip install ultralytics`):
     Place `yolov8n.pt` in this folder.

   When neither model is present, the Vehicle Detection endpoint gracefully runs in
   **DEMONSTRATION MODE** using OpenCV background/contour motion analysis (or Pillow image analysis if OpenCV is unavailable) and explicitly marks `is_demo: true` in the JSON response and overlays a `"DEMO MODE"` banner on the annotated output.

3. **Optional Pretrained Road Damage / Pothole Detection Weights**:
   - Place an ONNX object detection model named `road_damage_best.onnx` (trained on RDD2022 / pothole classes) in this folder.
   - When absent, the Road Damage endpoint runs a texture/dark-region contour **DEMONSTRATION ANALYSIS** and explicitly marks `is_demo: true` with a clear disclaimer that it is NOT genuine pretrained AI detection.
