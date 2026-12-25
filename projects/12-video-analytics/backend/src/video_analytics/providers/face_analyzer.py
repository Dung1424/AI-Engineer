"""Bộ phân tích đa khuôn mặt local (100% offline/ONNX): OpenCV YuNet + HSEmotion (8 cảm xúc) + Age/Gender GoogLeNet."""

import time
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from video_analytics.domain.geometry import compute_iou
from video_analytics.domain.rules import TrackedDetection

try:
    import onnxruntime as ort

    ORT_AVAILABLE = True
except Exception:
    ort = None
    ORT_AVAILABLE = False

# Thứ tự 8 nhãn cảm xúc chuẩn AffectNet/AFEW của mô hình HSEmotion enet_b0_8_best_afew.onnx
HSEMOTION_LABELS = (
    "anger",
    "contempt",
    "disgust",
    "fear",
    "happiness",
    "neutral",
    "sadness",
    "surprise",
)

EMOTION_LABELS_VI = {
    "happiness": "Vui vẻ",
    "neutral": "Trung tính",
    "surprise": "Ngạc nhiên",
    "sadness": "Buồn",
    "anger": "Tức giận",
    "fear": "Lo lắng",
    "disgust": "Khó chịu",
    "contempt": "Khó chịu",
}

EMOTION_LABELS_ASCII = {
    "happiness": "Happy",
    "neutral": "Neutral",
    "surprise": "Surprise",
    "sadness": "Sad",
    "anger": "Angry",
    "fear": "Fear",
    "disgust": "Disgust",
    "contempt": "Upset",
}

EMOTION_SENTIMENT = {
    "happiness": "positive",
    "surprise": "positive",
    "neutral": "neutral",
    "sadness": "negative",
    "anger": "negative",
    "fear": "negative",
    "disgust": "negative",
    "contempt": "negative",
}

# 8 nhóm tuổi chuẩn Adience của age_googlenet.onnx và giá trị đại diện để tính kỳ vọng mượt
ADIENCE_AGE_MIDPOINTS = np.array([1.5, 5.0, 10.0, 18.0, 28.5, 40.5, 50.5, 68.0], dtype=np.float32)
GENDER_LABELS = ("male", "female")
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 1, 3)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 1, 3)
CAFFE_BGR_MEAN = np.array([104.0, 117.0, 123.0], dtype=np.float32).reshape(1, 1, 3)


def _softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - np.max(x, axis=-1, keepdims=True))
    return e / np.maximum(1e-9, np.sum(e, axis=-1, keepdims=True))


def age_to_group(age: float) -> str:
    if age <= 0.0:
        return "unknown"
    if age < 18.0:
        return "<18"
    if age <= 30.0:
        return "18-30"
    if age <= 45.0:
        return "31-45"
    if age <= 60.0:
        return "46-60"
    return ">60"


class FaceAnalyticsSession:
    """
    Phiên phân tích nhiều khuôn mặt cùng lúc trên video:
    - OpenCV YuNet phát hiện tối đa 30 khuôn mặt/khung hình kèm 5 điểm mốc mắt/mũi/miệng.
    - Batch HSEmotion (ONNX) phân loại 8 cảm xúc cơ bản.
    - Age & Gender GoogLeNet (ONNX) ước lượng nhóm tuổi & giới tính.
    - VelocityHybridMatcher gán track_id xuyên suốt để tổng hợp trung vị tuổi & cảm xúc chủ đạo theo từng người.
    """

    def __init__(self, models_dir: Path, matcher):
        self.models_dir = models_dir
        self.matcher = matcher
        self._yunet_path = models_dir / "face_detection_yunet_2023mar.onnx"
        self._emo_path = models_dir / "enet_b0_8_best_afew.onnx"
        self._age_path = models_dir / "age_googlenet.onnx"
        self._gen_path = models_dir / "gender_googlenet.onnx"

        if not self._yunet_path.is_file():
            raise RuntimeError(f"Thiếu trọng số YuNet: {self._yunet_path.name}")
        if not ORT_AVAILABLE:
            raise RuntimeError("Thiếu thư viện onnxruntime cho chế độ Cảm xúc & Tuổi.")

        self._detector = None
        self._detector_size: Tuple[int, int] = (0, 0)

        # Dùng CPUExecutionProvider ổn định cho model nhỏ 224×224 (nhanh ~6-12ms/khuôn mặt, không lỗi CoreML dynamic batch)
        providers = ["CPUExecutionProvider"]
        self._emo_sess = (
            ort.InferenceSession(str(self._emo_path), providers=providers)
            if self._emo_path.is_file()
            else None
        )
        self._age_sess = (
            ort.InferenceSession(str(self._age_path), providers=providers)
            if self._age_path.is_file()
            else None
        )
        self._gen_sess = (
            ort.InferenceSession(str(self._gen_path), providers=providers)
            if self._gen_path.is_file()
            else None
        )

    def _ensure_detector(self, w: int, h: int, score_threshold: float):
        if self._detector is None:
            self._detector = cv2.FaceDetectorYN.create(
                str(self._yunet_path),
                "",
                (w, h),
                score_threshold=max(0.35, min(0.85, score_threshold)),
                nms_threshold=0.35,
                top_k=40,
            )
            self._detector_size = (w, h)
        else:
            if self._detector_size != (w, h):
                self._detector.setInputSize((w, h))
                self._detector_size = (w, h)
            self._detector.setScoreThreshold(max(0.35, min(0.85, score_threshold)))

    @staticmethod
    def _crop_face(
        frame: np.ndarray, box: Tuple[float, float, float, float], pad_ratio: float = 0.20
    ) -> Optional[np.ndarray]:
        fh, fw = frame.shape[:2]
        x1, y1, x2, y2 = box
        bw, bh = max(1.0, x2 - x1), max(1.0, y2 - y1)
        px, py = bw * pad_ratio, bh * pad_ratio
        cx1 = max(0, int(round(x1 - px)))
        cy1 = max(0, int(round(y1 - py * 1.15)))
        cx2 = min(fw, int(round(x2 + px)))
        cy2 = min(fh, int(round(y2 + py * 0.9)))
        if (cx2 - cx1) < 18 or (cy2 - cy1) < 18:
            return None
        return frame[cy1:cy2, cx1:cx2]

    def _predict_attributes(
        self, emo_crops: List[np.ndarray], demo_crops: List[np.ndarray]
    ) -> List[dict]:
        n = len(emo_crops)
        results = [
            {
                "age": 0.0,
                "gender": "unknown",
                "emotion": "neutral",
                "emotion_conf": 0.5,
                "sentiment": "neutral",
                "emotion_probs": {},
            }
            for _ in range(n)
        ]
        if n == 0:
            return results

        # 1. Batch HSEmotion (8 cảm xúc AffectNet — dùng khung cắt sát mặt để tránh nhiễu nền/áo)
        if self._emo_sess is not None:
            in_name = self._emo_sess.get_inputs()[0].name
            batch = []
            for crop in emo_crops:
                rgb = cv2.cvtColor(cv2.resize(crop, (224, 224)), cv2.COLOR_BGR2RGB).astype(
                    np.float32
                )
                norm = (rgb / 255.0 - IMAGENET_MEAN) / IMAGENET_STD
                batch.append(np.transpose(norm, (2, 0, 1)))
            inp = np.stack(batch, axis=0).astype(np.float32)
            logits = self._emo_sess.run(None, {in_name: inp})[0]
            probs = _softmax(logits)
            for i in range(n):
                idx = int(np.argmax(probs[i]))
                emo = HSEMOTION_LABELS[idx]
                results[i]["emotion"] = emo
                results[i]["emotion_conf"] = round(float(probs[i, idx]), 3)
                results[i]["sentiment"] = EMOTION_SENTIMENT.get(emo, "neutral")
                results[i]["emotion_probs"] = {
                    HSEMOTION_LABELS[k]: round(float(probs[i, k]), 3)
                    for k in range(len(HSEMOTION_LABELS))
                }

        # 2. Age & Gender GoogLeNet (batch=1, giữ viền đầu/tóc rộng 20% theo chuẩn Adience)
        age_in = self._age_sess.get_inputs()[0].name if self._age_sess is not None else ""
        gen_in = self._gen_sess.get_inputs()[0].name if self._gen_sess is not None else ""
        for i, crop in enumerate(demo_crops):
            bgr = cv2.resize(crop, (224, 224)).astype(np.float32) - CAFFE_BGR_MEAN
            tensor = np.transpose(bgr, (2, 0, 1))[np.newaxis, ...].astype(np.float32)
            if self._age_sess is not None:
                out_age = self._age_sess.run(None, {age_in: tensor})[0][0]
                age_probs = (
                    out_age
                    if (np.min(out_age) >= 0.0 and abs(float(np.sum(out_age)) - 1.0) < 0.05)
                    else _softmax(out_age)
                )
                est_age = float(np.dot(age_probs[:8], ADIENCE_AGE_MIDPOINTS))
                results[i]["age"] = round(max(3.0, min(80.0, est_age)), 1)
            if self._gen_sess is not None:
                out_gen = self._gen_sess.run(None, {gen_in: tensor})[0][0]
                g_idx = int(np.argmax(out_gen[:2]))
                results[i]["gender"] = GENDER_LABELS[g_idx]

        return results

    def track_frame(
        self, frame: np.ndarray, confidence_threshold: float = 0.55
    ) -> List[TrackedDetection]:
        h, w = frame.shape[:2]
        self._ensure_detector(w, h, score_threshold=confidence_threshold)
        _, faces = self._detector.detect(frame)

        raw_dets: List[Tuple[Tuple[float, float, float, float], str, float]] = []
        emo_crops: List[np.ndarray] = []
        demo_crops: List[np.ndarray] = []
        valid_indices: List[int] = []

        if faces is not None and len(faces) > 0:
            for row in faces:
                x, y, bw, bh = float(row[0]), float(row[1]), float(row[2]), float(row[3])
                score = float(row[-1])
                if bw < 20.0 or bh < 20.0:
                    continue
                x1 = max(0.0, x)
                y1 = max(0.0, y)
                x2 = min(float(w), x + bw)
                y2 = min(float(h), y + bh)
                box = (x1, y1, x2, y2)
                emo_crop = self._crop_face(frame, box, pad_ratio=0.04)
                demo_crop = self._crop_face(frame, box, pad_ratio=0.20)
                if emo_crop is None or demo_crop is None:
                    continue
                valid_indices.append(len(raw_dets))
                raw_dets.append((box, "person", score))
                emo_crops.append(emo_crop)
                demo_crops.append(demo_crop)

        attrs_list = self._predict_attributes(emo_crops, demo_crops)

        tracked = self.matcher.update(
            raw_detections=raw_dets,
            high_thresh=max(0.35, confidence_threshold),
            low_thresh=0.25,
        )
        for td in tracked:
            best_attr = None
            best_iou = 0.45
            for idx_det, attr in zip(valid_indices, attrs_list):
                iou = compute_iou(td.bbox, raw_dets[idx_det][0])
                if iou > best_iou:
                    best_iou = iou
                    best_attr = attr
            td.face_attrs = best_attr
        return tracked


class LiveFaceStreamSession:
    """
    Phiên phân tích Webcam trực tiếp theo từng khung hình JPEG trong RAM (không lưu ảnh/video):
    - Dùng FaceAnalyticsSession (YuNet + HSEmotion cắt sát mặt + Age/Gender GoogLeNet).
    - Làm mượt tuổi (trung vị 24 mẫu gần nhất), giới tính (bỏ phiếu tích lũy) và cảm xúc
      (trung bình xác suất 3 khung gần nhất để phản hồi nhanh <0.5s khi cười/cau mày mà không nhấp nháy).
    """

    def __init__(self, face_session: FaceAnalyticsSession):
        self.face_session = face_session
        self._state: Dict[int, dict] = {}

    def reset(self) -> None:
        self._state.clear()
        matcher = getattr(self.face_session, "matcher", None)
        if matcher is not None and hasattr(matcher, "reset"):
            matcher.reset()

    def process_jpeg_bytes(self, data: bytes, confidence_threshold: float = 0.50) -> dict:
        t0 = time.perf_counter()
        arr = np.frombuffer(data, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is None or frame.size == 0:
            return {
                "type": "error",
                "message": "Không giải mã được khung hình JPEG từ webcam.",
            }
        fh, fw = frame.shape[:2]
        if fw > 720:
            scale = 720.0 / float(fw)
            frame = cv2.resize(frame, (720, max(120, int(round(fh * scale)))))
            fh, fw = frame.shape[:2]

        tracked = self.face_session.track_frame(
            frame, confidence_threshold=max(0.35, min(0.85, confidence_threshold))
        )
        now = time.monotonic()

        faces_out: List[dict] = []
        ages_for_avg: List[float] = []
        sent_counts = {"positive": 0, "neutral": 0, "negative": 0}
        gen_counts = {"male": 0, "female": 0}

        for td in tracked:
            attr = td.face_attrs or {}
            st = self._state.get(td.track_id)
            if st is None:
                st = {
                    "ages": deque(maxlen=24),
                    "gender_scores": {"male": 0.0, "female": 0.0},
                    "prob_window": deque(maxlen=3),
                    "last_seen": now,
                }
                self._state[td.track_id] = st
            st["last_seen"] = now

            raw_age = float(attr.get("age", 0.0) or 0.0)
            if raw_age > 0.0:
                st["ages"].append(raw_age)
            raw_gen = str(attr.get("gender") or "")
            if raw_gen in ("male", "female"):
                st["gender_scores"][raw_gen] = st["gender_scores"].get(raw_gen, 0.0) + max(
                    0.2, td.confidence
                )
            raw_probs = attr.get("emotion_probs") or {}
            if raw_probs:
                st["prob_window"].append(raw_probs)

            # Trung vị tuổi ổn định
            if st["ages"]:
                s_ages = sorted(st["ages"])
                mid = len(s_ages) // 2
                smooth_age = round(
                    s_ages[mid]
                    if len(s_ages) % 2 == 1
                    else (s_ages[mid - 1] + s_ages[mid]) / 2.0,
                    1,
                )
            else:
                smooth_age = raw_age

            # Giới tính bỏ phiếu ổn định
            g_m = st["gender_scores"].get("male", 0.0)
            g_f = st["gender_scores"].get("female", 0.0)
            smooth_gender = "male" if g_m >= g_f and g_m > 0 else ("female" if g_f > 0 else "unknown")

            # Làm mượt 8 xác suất cảm xúc trên 3 khung gần nhất
            smooth_probs: Dict[str, float] = {}
            if st["prob_window"]:
                for lbl in HSEMOTION_LABELS:
                    vals = [float(p.get(lbl, 0.0)) for p in st["prob_window"]]
                    smooth_probs[lbl] = round(sum(vals) / len(vals), 3)
                dom_emo = max(smooth_probs.items(), key=lambda kv: kv[1])[0]
                dom_conf = smooth_probs[dom_emo]
            else:
                dom_emo = str(attr.get("emotion") or "neutral")
                dom_conf = float(attr.get("emotion_conf", 0.5) or 0.5)
                smooth_probs = {lbl: (dom_conf if lbl == dom_emo else 0.0) for lbl in HSEMOTION_LABELS}

            sentiment = EMOTION_SENTIMENT.get(dom_emo, "neutral")
            x1, y1, x2, y2 = td.bbox
            faces_out.append(
                {
                    "track_id": td.track_id,
                    "bbox": [
                        round(max(0.0, x1 / fw), 4),
                        round(max(0.0, y1 / fh), 4),
                        round(min(1.0, x2 / fw), 4),
                        round(min(1.0, y2 / fh), 4),
                    ],
                    "confidence": round(float(td.confidence), 3),
                    "age": smooth_age,
                    "age_group": age_to_group(smooth_age),
                    "samples_count": len(st["ages"]),
                    "gender": smooth_gender,
                    "gender_vi": "Nam" if smooth_gender == "male" else ("Nữ" if smooth_gender == "female" else "Chưa rõ"),
                    "emotion": dom_emo,
                    "emotion_vi": EMOTION_LABELS_VI.get(dom_emo, "Trung tính"),
                    "emotion_conf": round(float(dom_conf), 3),
                    "sentiment": sentiment,
                    "emotion_probs": smooth_probs,
                }
            )
            if smooth_age > 0:
                ages_for_avg.append(smooth_age)
            sent_counts[sentiment] = sent_counts.get(sentiment, 0) + 1
            if smooth_gender in gen_counts:
                gen_counts[smooth_gender] += 1

        # Dọn các track không còn xuất hiện quá 4 giây
        for tid in [k for k, v in self._state.items() if (now - v["last_seen"]) > 4.0]:
            self._state.pop(tid, None)

        # Sắp xếp khuôn mặt lớn nhất (gần cam nhất) lên đầu
        faces_out.sort(
            key=lambda f: (f["bbox"][2] - f["bbox"][0]) * (f["bbox"][3] - f["bbox"][1]),
            reverse=True,
        )
        inference_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {
            "type": "result",
            "inference_ms": inference_ms,
            "width": fw,
            "height": fh,
            "faces": faces_out,
            "summary": {
                "faces_count": len(faces_out),
                "avg_age": round(sum(ages_for_avg) / len(ages_for_avg), 1) if ages_for_avg else 0.0,
                "sentiment_breakdown": sent_counts,
                "gender_breakdown": gen_counts,
            },
        }
