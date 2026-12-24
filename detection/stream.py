"""
Streaming wrapper around the ORIGINAL parking detection logic.

Nothing about how slots are detected/counted has been changed:
- Same YOLO_Detection() call (utilis.py, untouched)
- Same drawPolygons() occupancy logic (utilis.py, untouched)
- Same label_detection() drawing (utilis.py, untouched)
- Same "point inside polygon" rule used in the original main.py

The only thing added here is code to turn each processed frame into a
JPEG stream that Flask can serve, and to keep the latest slot counts
in memory so the dashboard can display them.
"""

import os
import threading
import time

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from detection.utilis import YOLO_Detection, drawPolygons, label_detection

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "models", "yolov8n.pt")
ROI_PATH = os.path.join(BASE_DIR, "data", "Space_ROIs")
VIDEO_PATH = os.path.join(BASE_DIR, "data", "input_video", "parking_space.mp4")


class ParkingDetector:
    """Holds the model/ROIs and the latest live stats, exactly like main.py did,
    but keeps the numbers available for the web dashboard instead of only
    drawing them onto an cv2.imshow() window."""

    def __init__(self):
        self._lock = threading.Lock()
        self._model = None
        self._pos_list = []
        self._stats = {"total": 0, "occupied": 0, "available": 0}
        self._loaded = False

    def load(self):
        """Loads the YOLO model and ROI polygons (same as original main.py)."""
        if self._loaded:
            return
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model = YOLO(MODEL_PATH)
        model.to(device)

        import pickle
        with open(ROI_PATH, "rb") as f:
            pos_list = pickle.load(f)

        with self._lock:
            self._model = model
            self._pos_list = pos_list
            self._stats["total"] = len(pos_list)
            self._loaded = True

    def get_stats(self):
        with self._lock:
            return dict(self._stats)

    def _set_stats(self, occupied, total):
        with self._lock:
            self._stats["occupied"] = occupied
            self._stats["total"] = total
            self._stats["available"] = max(total - occupied, 0)

    def frame_generator(self):
        """Same per-frame pipeline as the original main.py while-loop,
        adapted to yield MJPEG bytes instead of calling cv2.imshow()."""
        self.load()

        cap = cv2.VideoCapture(VIDEO_PATH)
        width = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
        height = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)

        while True:
            ret, frame = cap.read()
            if not ret:
                # loop the demo video for continuous dashboard playback
                cap.release()
                cap = cv2.VideoCapture(VIDEO_PATH)
                continue

            # ---- ORIGINAL DETECTION LOGIC (unchanged) ----
            boxes, classes, names = YOLO_Detection(self._model, frame)

            detection_points = []
            for box in boxes:
                x1, y1, x2, y2 = box
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2
                detection_points.append((int(center_x), int(center_y)))

            frame, occupied_count = drawPolygons(frame, self._pos_list, detection_points=detection_points)
            available_count = len(self._pos_list) - occupied_count

            font = cv2.FONT_HERSHEY_SIMPLEX
            cv2.rectangle(frame, (int((width / 2) - 200), 5), (int((width / 2) - 40), 40), (250, 250, 250), -1)
            cv2.putText(frame, f"Fill Slots: {occupied_count}", (int((width / 2) - 190), 30),
                        cv2.FONT_HERSHEY_COMPLEX_SMALL, 0.95, (50, 50, 50), 1, cv2.LINE_AA)
            cv2.rectangle(frame, (int(width / 2), 5), (int((width / 2) + 175), 40), (250, 250, 250), -1)
            cv2.putText(frame, f"Free Slots: {available_count}", (int((width / 2) + 10), 30),
                        cv2.FONT_HERSHEY_COMPLEX_SMALL, 0.95, (50, 50, 50), 1, cv2.LINE_AA)

            for box, cls in zip(boxes, classes):
                x1, y1, x2, y2 = box
                name = names[int(cls)]
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2
                center_point = (int(center_x), int(center_y))

                cv2.circle(frame, center_point, 1, (255, 255, 255), thickness=2)

                detection_in_polygon = False
                for pos in self._pos_list:
                    matching_result = cv2.pointPolygonTest(np.array(pos, dtype=np.int32), center_point, False)
                    if matching_result >= 0:
                        detection_in_polygon = True
                        break

                if detection_in_polygon:
                    label_detection(frame=frame, text=str(name), tbox_color=(50, 50, 50), left=x1, top=y1, bottom=x2, right=y2)
                else:
                    label_detection(frame=frame, text=str(name), tbox_color=(100, 25, 50), left=x1, top=y1, bottom=x2, right=y2)
            # ---- END ORIGINAL DETECTION LOGIC ----

            self._set_stats(occupied_count, len(self._pos_list))

            ok, buffer = cv2.imencode(".jpg", frame)
            if not ok:
                continue
            frame_bytes = buffer.tobytes()

            yield (b"--frame\r\n"
                   b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")

            # keep the stream close to the source video's natural pace
            time.sleep(0.03)


detector = ParkingDetector()
