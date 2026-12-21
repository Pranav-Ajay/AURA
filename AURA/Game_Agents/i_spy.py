from pathlib import Path
from collections import Counter
import os
import random
import threading
import time
from typing import Callable, Optional

import cv2
from ultralytics import YOLO

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DET_MODEL_PATH = str(BASE_DIR / "Stress classification" / "best3.pt")
DEFAULT_CLS_MODEL_PATH = str(BASE_DIR / "Game_agents" / "I SPY MY LITTLE EYE" / "yolo26x-cls.pt")


def _load_yolo_safe(model_path: str, fallback_name: str):
    if model_path and os.path.exists(model_path):
        return YOLO(model_path)
    return YOLO(fallback_name)


def compute_iou(box_a, box_b):
    """Compute Intersection over Union between two (x1, y1, x2, y2) boxes."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b

    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)

    inter_area = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter_area == 0:
        return 0.0

    area_a = max(0, ax2 - ax1) * max(0, ay2 - ay1)
    area_b = max(0, bx2 - bx1) * max(0, by2 - by1)
    union_area = area_a + area_b - inter_area
    return inter_area / union_area if union_area > 0 else 0.0


def match_previous_item(box, prev_items, iou_threshold=0.35):
    """Find best overlapping cached item so labels stay tied to moving boxes."""
    best_item = None
    best_iou = iou_threshold
    for item in prev_items:
        iou = compute_iou(box, item["box"])
        if iou > best_iou:
            best_iou = iou
            best_item = item
    return best_item


def make_square_crop(frame, x1, y1, x2, y2, pad_ratio=0.22, min_upscale_side=224):
    """Extract a padded square crop and upscale small distant crops cleanly."""
    h_frame, w_frame = frame.shape[:2]
    box_w = x2 - x1
    box_h = y2 - y1

    cx = (x1 + x2) // 2
    cy = (y1 + y2) // 2
    side = int(max(box_w, box_h) * (1.0 + 2.0 * pad_ratio))
    half = max(1, side // 2)

    sx1 = max(0, cx - half)
    sy1 = max(0, cy - half)
    sx2 = min(w_frame, cx + half)
    sy2 = min(h_frame, cy + half)

    crop = frame[sy1:sy2, sx1:sx2]
    if crop.size == 0:
        return crop

    # Upscale small crops from distant objects so fine details aren't lost
    ch, cw = crop.shape[:2]
    if max(ch, cw) < min_upscale_side:
        scale = min_upscale_side / float(max(ch, cw))
        new_w = max(1, int(round(cw * scale)))
        new_h = max(1, int(round(ch * scale)))
        crop = cv2.resize(crop, (new_w, new_h), interpolation=cv2.INTER_CUBIC)

    return crop


def smooth_label(history, fallback_label, fallback_conf):
    """Return majority-voted label and average confidence from recent history."""
    if not history:
        return fallback_label, fallback_conf

    labels_only = [lbl for lbl, _ in history]
    top_label, _ = Counter(labels_only).most_common(1)[0]
    matching_confs = [conf for lbl, conf in history if lbl == top_label]
    avg_conf = sum(matching_confs) / len(matching_confs)
    return top_label, avg_conf


class GameControlInterrupt(Exception):
    """Raised internally when user or robot stops/switches mid-turn."""

    def __init__(self, result: dict):
        super().__init__(result.get("action", "stop"))
        self.result = result


class RobotGameSession:
    """
    Wraps physical robot I/O (TTS, STT, expressions, idle timeout, hardware interrupts),
    stop/switch voice commands, and timed stress-level adaptation.
    """

    STOP_WORDS = {"stop", "quit", "exit", "back", "end game", "stop game", "cancel game"}
    SWITCH_PHRASES = (
        "switch game",
        "switch the game",
        "change game",
        "change the game",
        "another game",
        "different game",
        "new game",
        "play something else",
        "switch to ",
    )

    def __init__(
        self,
        game_name: str,
        stress_level: str = "high",
        get_current_stress_fn: Optional[Callable[[], str]] = None,
        speak_fn: Optional[Callable[[str], None]] = None,
        listen_fn: Optional[Callable[[], str]] = None,
        expression_fn: Optional[Callable[[str], None]] = None,
        hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
        adapt_interval_sec: float = 90.0,
        idle_timeout_sec: float = 45.0,
    ):
        self.game_name = game_name
        self.stress_level = (stress_level or "high").strip().lower()
        self.get_current_stress_fn = get_current_stress_fn
        self.speak_fn = speak_fn or print
        self.listen_fn = listen_fn or input
        self.expression_fn = expression_fn or (lambda expr: None)
        self.hardware_interrupt_fn = hardware_interrupt_fn
        self.adapt_interval_sec = adapt_interval_sec
        self.idle_timeout_sec = idle_timeout_sec

        self.start_time = time.monotonic()
        self.last_adapt_check = self.start_time
        self.difficulty_reduced = False
        self.robot_switch_offered = False

    def say(self, text: str, expression: Optional[str] = None):
        if expression:
            self.expression_fn(expression)
        self.speak_fn(text)

    def react(self, expression: str):
        self.expression_fn(expression)

    def _check_hardware_interrupt(self):
        if self.hardware_interrupt_fn:
            reason = self.hardware_interrupt_fn()
            if reason:
                self.say(
                    f"Pausing {self.game_name} for a moment ({reason}).",
                    expression="gentle_pulse",
                )
                raise GameControlInterrupt({"action": "stop", "reason": f"hardware:{reason}"})

    def _raw_listen(self, prompt: str = "") -> str:
        if prompt:
            self.say(prompt)

        if self.listen_fn is input:
            holder: list[str] = []
            done = threading.Event()

            def _read():
                try:
                    holder.append(input())
                except EOFError:
                    holder.append("stop")
                finally:
                    done.set()

            t = threading.Thread(target=_read, daemon=True)
            t.start()
            if not done.wait(timeout=self.idle_timeout_sec):
                self.say(
                    "Take your time—I'm right here whenever you're ready, or say 'stop' to take a break.",
                    expression="gentle_pulse",
                )
                done.wait()
            return holder[0] if holder else ""

        return self.listen_fn()

    def ask(self, prompt: str = "") -> str:
        """
        Reads user response while intercepting hardware interrupts, stop commands,
        and game-switch requests at any point in the game.
        """
        self._check_hardware_interrupt()
        raw = (self._raw_listen(prompt) or "").strip()
        lower = raw.lower()

        if lower in self.STOP_WORDS or any(lower == f"aura {w}" for w in self.STOP_WORDS):
            self.say(f"Stopping {self.game_name}. Let's take a breather!", expression="calm_nod")
            raise GameControlInterrupt({"action": "stop", "reason": "user_request"})

        for phrase in self.SWITCH_PHRASES:
            if phrase in lower:
                target = None
                if "switch to " in lower:
                    target = lower.split("switch to ", 1)[1].strip() or None
                elif "play " in lower and "something else" not in lower:
                    target = lower.split("play ", 1)[1].strip() or None
                self.say("Sure thing! Let's switch games.", expression="happy_nod")
                raise GameControlInterrupt(
                    {
                        "action": "switch",
                        "target_game": target,
                        "reason": "user_request",
                    }
                )

        return raw

    def check_stress_adaptation(self, on_reduce_difficulty: Optional[Callable[[], Optional[str]]] = None):
        """
        Periodically checks if stress has stayed high over `adapt_interval_sec`.
        1st trigger: reduces difficulty via callback and informs the user.
        2nd trigger: offers a robot-initiated game switch if stress still hasn't eased.
        """
        now = time.monotonic()
        if (now - self.last_adapt_check) < self.adapt_interval_sec:
            return
        self.last_adapt_check = now

        current_stress = (
            self.get_current_stress_fn().strip().lower()
            if self.get_current_stress_fn
            else self.stress_level
        )

        if current_stress not in {"high", "negative", "stressed"}:
            return

        if not self.difficulty_reduced:
            self.difficulty_reduced = True
            msg = None
            if on_reduce_difficulty:
                msg = on_reduce_difficulty()
            self.say(
                msg or "Let's make this a little lighter and easier so you can relax.",
                expression="gentle_pulse",
            )
            return

        if not self.robot_switch_offered:
            self.robot_switch_offered = True
            self.say(
                "You still seem a bit tense—would you like me to switch to an even calmer game for you?",
                expression="curious_tilt",
            )
            reply = self.ask().lower()
            if any(w in reply for w in ("yes", "yeah", "yep", "sure", "ok", "okay", "switch", "please")):
                raise GameControlInterrupt(
                    {
                        "action": "switch",
                        "target_game": None,
                        "reason": "robot_wish",
                    }
                )
            self.say("No problem at all, we'll keep going right here at your pace.", expression="calm_nod")


def i_spy(
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
    det_model_path: str = DEFAULT_DET_MODEL_PATH,
    cls_model_path: str = DEFAULT_CLS_MODEL_PATH,
    camera_index: int = 0,
) -> dict:
    session = RobotGameSession(
        game_name="I Spy",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    hint_state = {"extra_clue": False}

    def _reduce_difficulty():
        hint_state["extra_clue"] = True
        return "I'll give you a helpful extra clue about the object so it's super easy to spot."

    cap = None
    try:
        yolo_model = _load_yolo_safe(det_model_path, "yolov8n.pt")
        yolo_cls_model = _load_yolo_safe(cls_model_path, "yolov8n-cls.pt")

        session.react("curious_tilt")
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            session.say("ERROR: Could not open camera.", expression="gentle_pulse")
            return {"action": "stop", "reason": "camera_unavailable"}

        frame_count = 0
        tracked_items = []
        detected_labels = []
        CLS_INTERVAL = 5
        MIN_BOX_SIZE = 22
        MIN_CLS_CONF = 0.25
        HISTORY_LEN = 6
        DET_IMGSZ = 960

        while True:
            session._check_hardware_interrupt()
            ret, frame = cap.read()
            if not ret:
                break

            frame_count += 1

            # Higher imgsz + slightly lower conf helps detect smaller, farther objects
            results = yolo_model(
                frame,
                imgsz=DET_IMGSZ,
                conf=0.45,
                iou=0.45,
                verbose=False,
            )

            raw_boxes = []
            crops = []

            for result in results:
                for box in result.boxes:
                    cls_id = int(box.cls[0])
                    det_label = yolo_model.names[cls_id]
                    det_conf = float(box.conf[0])

                    if det_label == "person":
                        continue

                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    x1 = max(0, min(frame.shape[1] - 1, x1))
                    y1 = max(0, min(frame.shape[0] - 1, y1))
                    x2 = max(0, min(frame.shape[1], x2))
                    y2 = max(0, min(frame.shape[0], y2))

                    if (x2 - x1) < MIN_BOX_SIZE or (y2 - y1) < MIN_BOX_SIZE:
                        continue

                    crop = make_square_crop(frame, x1, y1, x2, y2, pad_ratio=0.22)
                    if crop.size == 0:
                        continue

                    raw_boxes.append(((x1, y1, x2, y2), det_label, det_conf))
                    crops.append(crop)

            if crops and (frame_count % CLS_INTERVAL == 1 or not tracked_items):
                cls_results = yolo_cls_model(crops, imgsz=224, verbose=False)
                updated = []

                for (draw_box, det_label, det_conf), cls_res in zip(raw_boxes, cls_results):
                    top1_idx = int(cls_res.probs.top1)
                    top1_conf = float(cls_res.probs.top1conf)
                    raw_pred = yolo_cls_model.names[top1_idx]

                    if top1_conf >= MIN_CLS_CONF:
                        obs_label, obs_conf = raw_pred, top1_conf
                    else:
                        obs_label, obs_conf = det_label, det_conf

                    prev = match_previous_item(draw_box, tracked_items)
                    history = list(prev["history"]) if prev is not None else []
                    history.append((obs_label, obs_conf))
                    history = history[-HISTORY_LEN:]

                    smoothed_lbl, smoothed_conf = smooth_label(history, obs_label, obs_conf)

                    updated.append({
                        "box": draw_box,
                        "label": smoothed_lbl,
                        "conf": smoothed_conf,
                        "history": history,
                    })
                tracked_items = updated
            elif not crops:
                tracked_items = []
            else:
                refreshed = []
                for draw_box, det_label, det_conf in raw_boxes:
                    matched = match_previous_item(draw_box, tracked_items)
                    if matched is not None:
                        refreshed.append({
                            "box": draw_box,
                            "label": matched["label"],
                            "conf": matched["conf"],
                            "history": matched["history"],
                        })
                    else:
                        refreshed.append({
                            "box": draw_box,
                            "label": det_label,
                            "conf": det_conf,
                            "history": [(det_label, det_conf)],
                        })
                tracked_items = refreshed

            for item in tracked_items:
                x1, y1, x2, y2 = item["box"]
                label = str(item["label"]).strip()
                if label and label.lower() != "label_detection" and label not in detected_labels:
                    detected_labels.append(label)
                display_label = f"{label} ({item['conf']:.2f})"

                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(
                    frame,
                    display_label,
                    (x1, max(20, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (0, 255, 0),
                    2,
                )

            cv2.imshow("YOLO Detection + YOLO Cls", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break

        items = detected_labels if detected_labels else ["cup"]
        target = random.choice(items).strip()
        letter = target[0]

        session.say(
            f"I spy with my little eye something beginning with the letter: {letter}",
            expression="happy_nod",
        )
        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            if hint_state["extra_clue"]:
                session.say(
                    f"Extra clue: it has {len(target)} characters and starts with '{letter}'.",
                    expression="curious_tilt",
                )

            answer = session.ask().strip()
            if not answer:
                session.say("Please say or type your guess.")
                continue

            if answer.lower() == target.lower():
                session.say("Correct!", expression="celebrate")
                break
            if answer[0].lower() != target[0].lower():
                session.say(f"Incorrect! The first letter is: {target[0]}", expression="gentle_pulse")
            else:
                session.say("Try again", expression="curious_tilt")

        return {"action": "completed"}

    except GameControlInterrupt as ctrl:
        return ctrl.result
    finally:
        if cap is not None and cap.isOpened():
            cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    i_spy()