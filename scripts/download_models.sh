#!/usr/bin/env bash
# Downloads the face models (OpenCV Zoo) and a small offline English speech model (Vosk).
# If a link has moved, the files are listed at https://github.com/opencv/opencv_zoo
# (models/face_detection_yunet and models/face_recognition_sface) and https://alphacephei.com/vosk/models
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p models

curl -L -o models/face_detection_yunet_2023mar.onnx \
  https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
curl -L -o models/face_recognition_sface_2021dec.onnx \
  https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx

if [ ! -d models/vosk-model-small-en-us-0.15 ]; then
  curl -L -o /tmp/vosk-model.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
  unzip -q /tmp/vosk-model.zip -d models
  rm /tmp/vosk-model.zip
fi
echo "Models are in ./models"
