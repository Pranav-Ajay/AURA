from pathlib import Path
import os
import threading
import time
from typing import Callable, Optional

import cv2
import numpy as np
from tensorflow.keras.models import load_model
from ultralytics import YOLO

BASE_PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_YOLO_FACE_PATH = str(BASE_PROJECT_DIR / "Stress classification" / "best3.pt") if (BASE_PROJECT_DIR / "Stress classification").exists() else str(BASE_PROJECT_DIR / "best3.pt")
DEFAULT_CNN_EMOTION_PATH = str(BASE_PROJECT_DIR / "Stress classification" / "ResNet50_Emotion_Final (1).keras") if (BASE_PROJECT_DIR / "Stress classification").exists() else str(BASE_PROJECT_DIR / "ResNet50_Emotion_Final (1).keras")


def _load_yolo_safe(model_path: str, fallback_name: str = "yolov8n.pt"):
    if model_path and os.path.exists(model_path):
        return YOLO(model_path)
    return YOLO(fallback_name)


class EmotionMonitor:
    """
    Holds thread-safe live emotion and stress state for AURA and game agents.
    """

    def __init__(
        self,
        on_stress_change_fn: Optional[Callable[[str, bool], None]] = None,
        user_id: str = "user_001",
        persist_to_db: bool = True,
        persist_interval_sec: float = 5.0,
        source: str = "camera",
        active_context: str = "emotion_classifier",
    ):
        self._lock = threading.Lock()
        self.current_label: str = "neutral"
        self.current_confidence: float = 0.0
        self.stress_streak: int = 0
        self.is_stressed: bool = False
        self.last_updated: float = time.monotonic()
        self._on_stress_change_fn = on_stress_change_fn
        self.user_id = user_id
        self.persist_to_db = persist_to_db
        self.persist_interval_sec = persist_interval_sec
        self.source = source
        self.active_context = active_context
        self._last_persisted_at: float = 0.0
        self._db = None
        if self.persist_to_db:
            try:
                import sys
                root = BASE_PROJECT_DIR.parent if (BASE_PROJECT_DIR.parent / "aura_db").exists() else BASE_PROJECT_DIR
                if str(root) not in sys.path:
                    sys.path.insert(0, str(root))
                from aura_db import crud as aura_db_crud
                self._db = aura_db_crud
            except Exception:
                self._db = None

    def update(self, label: str, confidence: float, stress_streak: int, is_stressed: bool):
        changed = False
        label_changed = False
        now_mono = time.monotonic()
        with self._lock:
            prev_stressed = self.is_stressed
            prev_label = self.current_label
            self.current_label = label
            self.current_confidence = confidence
            self.stress_streak = stress_streak
            self.is_stressed = is_stressed
            self.last_updated = now_mono
            changed = prev_stressed != is_stressed
            label_changed = prev_label != label
            should_persist = self.persist_to_db and self._db is not None and (
                changed or label_changed or (now_mono - self._last_persisted_at >= self.persist_interval_sec)
            )
            if should_persist:
                self._last_persisted_at = now_mono

        if should_persist:
            try:
                stress_val = "high" if is_stressed else label
                self._db.create_stress_emotion(
                    user_id=self.user_id,
                    stress_level=stress_val,
                    confidence=confidence,
                    source=self.source,
                    active_context=self.active_context,
                )
            except Exception:
                pass

        if changed and self._on_stress_change_fn:
            self._on_stress_change_fn(label, is_stressed)

    def get_stress_level(self) -> str:
        """Returns 'high' when sustained stress is active, else mapped emotion state."""
        with self._lock:
            if self.is_stressed:
                return "high"
            if self.current_label == "negative":
                return "negative"
            if self.current_label == "positive":
                return "low"
            return "moderate"

    def get_snapshot(self) -> dict:
        with self._lock:
            return {
                "emotion": self.current_label,
                "confidence": self.current_confidence,
                "stress_streak": self.stress_streak,
                "is_stressed": self.is_stressed,
                "stress_level": (
                    "high"
                    if self.is_stressed
                    else ("negative" if self.current_label == "negative" else "normal")
                ),
                "updated_at": self.last_updated,
            }


def run_emotion_classification(
    yolo_model_path: str = DEFAULT_YOLO_FACE_PATH,
    cnn_model_path: str = DEFAULT_CNN_EMOTION_PATH,
    camera_index: int = 0,
    monitor: Optional[EmotionMonitor] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    stop_event: Optional[threading.Event] = None,
    show_window: bool = True,
) -> EmotionMonitor:
    active_monitor = monitor or EmotionMonitor()
    say = speak_fn or print
    react = expression_fn or (lambda expr: None)

    # ============================================================
    # LOAD MODELS
    # ============================================================
    i = 0
    yolo_model = _load_yolo_safe(yolo_model_path, "yolov8n.pt")
    cnn_model = load_model(cnn_model_path)

    # ============================================================
    # EMOTION CLASSES
    # ============================================================
    classes = [
        "negative",
        "neutral",
        "positive",
    ]

    # ============================================================
    # COLORS - BGR
    # ============================================================
    colors = {
        "negative": (0, 0, 255),
        "neutral": (255, 255, 255),
        "positive": (0, 255, 0),
    }

    # ============================================================
    # START CAMERA
    # ============================================================
    cap = cv2.VideoCapture(camera_index)

    if not cap.isOpened():
        say("ERROR: Could not open camera.")
        return active_monitor

    # ============================================================
    # MAIN LOOP
    # ============================================================
    try:
        while True:
            if stop_event is not None and stop_event.is_set():
                break

            if hardware_interrupt_fn is not None:
                hw_reason = hardware_interrupt_fn()
                if hw_reason:
                    react("gentle_pulse")
                    break

            ret, frame = cap.read()

            if not ret:
                print("ERROR: Could not read frame.")
                break

            # ========================================================
            # YOLO FACE DETECTION
            # ========================================================
            results = yolo_model(
                frame,
                conf=0.5,
                verbose=False,
            )

            # ========================================================
            # FIND HIGHEST-CONFIDENCE FACE
            # ========================================================
            best_box = None
            best_yolo_conf = 0.0

            for result in results:
                for box in result.boxes:
                    yolo_conf = float(
                        box.conf[0]
                    )

                    if yolo_conf < 0.5:
                        continue

                    if yolo_conf > best_yolo_conf:
                        best_yolo_conf = yolo_conf
                        best_box = box

            # ========================================================
            # PROCESS FACE
            # ========================================================
            if best_box is not None:
                # ----------------------------------------------------
                # GET YOLO COORDINATES
                # ----------------------------------------------------
                x1, y1, x2, y2 = map(
                    int,
                    best_box.xyxy[0],
                )

                # ----------------------------------------------------
                # FACE PADDING
                #
                # Give the CNN a little surrounding context.
                # ----------------------------------------------------
                width = x2 - x1
                height = y2 - y1

                padding_x = int(
                    width * 0.10
                )
                padding_y = int(
                    height * 0.10
                )

                x1 = max(
                    0,
                    x1 - padding_x,
                )
                y1 = max(
                    0,
                    y1 - padding_y,
                )
                x2 = min(
                    frame.shape[1],
                    x2 + padding_x,
                )
                y2 = min(
                    frame.shape[0],
                    y2 + padding_y,
                )

                # ====================================================
                # CROP FACE
                # ====================================================
                img_crop = frame[
                    y1:y2,
                    x1:x2,
                ]

                if img_crop.size != 0:
                    # =================================================
                    # RESIZE
                    # =================================================
                    img = cv2.resize(
                        img_crop,
                        (224, 224),
                        interpolation=cv2.INTER_AREA,
                    )

                    # =================================================
                    # BGR -> RGB
                    # =================================================
                    img = cv2.cvtColor(
                        img,
                        cv2.COLOR_BGR2RGB,
                    )

                    # =================================================
                    # IMPORTANT
                    #
                    # DO NOT /255 HERE
                    #
                    # Your trained model already contains:
                    #
                    # preprocess_input()
                    #
                    # =================================================
                    img = img.astype(
                        np.float32
                    )

                    # =================================================
                    # ADD BATCH DIMENSION
                    # =================================================
                    img = np.expand_dims(
                        img,
                        axis=0,
                    )

                    # =================================================
                    # CNN PREDICTION
                    # =================================================
                    pred = cnn_model.predict(
                        img,
                        verbose=0,
                    )[0]

                    # =================================================
                    # GET PREDICTED CLASS
                    # =================================================
                    class_idx = int(
                        np.argmax(pred)
                    )
                    confidence = float(
                        pred[class_idx]
                    )
                    label = classes[
                        class_idx
                    ]

                    # =================================================
                    # PRINT PROBABILITIES
                    # =================================================
                    print(
                        f"\nNegative: {pred[0] * 100:.1f}%"
                        f" | Neutral: {pred[1] * 100:.1f}%"
                        f" | Positive: {pred[2] * 100:.1f}%"
                    )
                    print(
                        f"Prediction: {label}"
                        f" | Confidence: {confidence * 100:.1f}%"
                        f" | Face: {best_yolo_conf:.2f}"
                    )

                    # =================================================
                    # DISPLAY COLOR
                    # =================================================
                    color = colors[
                        label
                    ]

                    # =================================================
                    # DRAW FACE BOX
                    # =================================================
                    cv2.rectangle(
                        frame,
                        (x1, y1),
                        (x2, y2),
                        color,
                        2,
                    )

                    # =================================================
                    # DISPLAY MAIN PREDICTION
                    # =================================================
                    text = (
                        f"{label.upper()} "
                        f"{confidence * 100:.1f}%"
                    )
                    cv2.putText(
                        frame,
                        text,
                        (
                            x1,
                            max(
                                25,
                                y1 - 10,
                            ),
                        ),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        color,
                        2,
                    )

                    # =================================================
                    # DISPLAY ALL PROBABILITIES & STRESS STREAK
                    # =================================================
                    y_text = y2 + 25
                    stressed_now = False

                    if max(pred) == pred[0]:
                        i += 1
                        if i >= 10:
                            stressed_now = True
                            react("gentle_pulse")
                    else:
                        i = 0

                    if y_text < frame.shape[0] - 50:
                        cv2.putText(
                            frame,
                            f"Neg: {pred[0] * 100:.0f}%",
                            (x1, y_text),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (0, 0, 255),
                            1,
                        )
                        cv2.putText(
                            frame,
                            f"Neu: {pred[1] * 100:.0f}%",
                            (
                                x1,
                                y_text + 20,
                            ),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (255, 255, 255),
                            1,
                        )
                        cv2.putText(
                            frame,
                            f"Pos: {pred[2] * 100:.0f}%",
                            (
                                x1,
                                y_text + 40,
                            ),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.5,
                            (0, 255, 0),
                            1,
                        )

                        if stressed_now:
                            cv2.putText(
                                frame,
                                f"Stressed: {pred[0] * 100:.0f}%",
                                (x1, y_text),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.5,
                                (0, 0, 255),
                                1,
                            )

                    active_monitor.update(
                        label=label,
                        confidence=confidence,
                        stress_streak=i,
                        is_stressed=stressed_now,
                    )

            # ========================================================
            # DISPLAY CAMERA
            # ========================================================
            if show_window:
                cv2.imshow(
                    "AURA Emotion Classification",
                    frame,
                )

            # ========================================================
            # PRESS Q TO QUIT
            # ========================================================
            if (cv2.waitKey(1) & 0xFF) == ord("q"):
                break

    # ============================================================
    # RELEASE
    # ============================================================
    finally:
        cap.release()
        cv2.destroyAllWindows()

    return active_monitor


if __name__ == "__main__":
    run_emotion_classification()