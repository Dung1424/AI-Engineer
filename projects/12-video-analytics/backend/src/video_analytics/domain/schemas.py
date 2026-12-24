"""Schema dữ liệu đầu vào/đầu ra nghiêm ngặt (Pydantic strict) cho Mây Vision."""

from typing import List, Literal, Tuple

from pydantic import BaseModel, ConfigDict, Field, field_validator

ALLOWED_CLASSES = ("person", "car", "motorcycle", "bicycle", "bus", "truck", "backpack")
CLASS_LABELS_VI = {
    "person": "Người",
    "car": "Ô tô",
    "motorcycle": "Xe máy",
    "bicycle": "Xe đạp",
    "bus": "Xe buýt",
    "truck": "Xe tải",
    "backpack": "Ba lô / Hành lý",
}

AnalyticsProfileId = Literal["traffic", "people", "fall_safety", "face_analytics", "mixed"]

ANALYTICS_PROFILES = {
    "traffic": {
        "id": "traffic",
        "label": "Giao thông",
        "short_label": "Giao thông",
        "description": "Chuyên phát hiện & bám vết phương tiện chạy nhanh, đếm làn và đo tốc độ km/h.",
        "allowed_classes": ("car", "truck", "bus", "motorcycle", "bicycle"),
        "coco_class_ids": [1, 2, 3, 5, 7],
        "supported_rule_types": ("tripwire_line", "speed_zone", "polygon_intrusion"),
        "default_engine": "yolo_hybrid",
        "default_fps": 15.0,
        "default_confidence": 0.25,
        "default_focus_crop": True,
        "nms_iou": 0.55,
        "track_buffer": 36,
        "max_dist_norm": 1.45,
        "prefer_hd_imgsz": False,
    },
    "people": {
        "id": "people",
        "label": "Con người",
        "short_label": "Con người",
        "description": "Chuyên đếm khách ra/vào, giám sát vùng cấm/vạch an toàn (Dwell Time) và bám vết đám đông.",
        "allowed_classes": ("person", "backpack"),
        "coco_class_ids": [0, 24],
        "supported_rule_types": ("polygon_intrusion", "tripwire_line"),
        "default_engine": "yolo_hybrid",
        "default_fps": 10.0,
        "default_confidence": 0.26,
        "default_focus_crop": False,
        "nms_iou": 0.62,
        "track_buffer": 60,
        "max_dist_norm": 0.95,
        "prefer_hd_imgsz": True,
    },
    "fall_safety": {
        "id": "fall_safety",
        "label": "Té ngã / Y tế",
        "short_label": "Té ngã",
        "description": "Phát hiện té ngã, ngất xỉu & bất động bất thường bằng khung xương 17 khớp YOLO11-Pose (hỗ trợ cảnh báo kiểm tra khẩn cấp, không thay thế chẩn đoán y khoa).",
        "allowed_classes": ("person",),
        "coco_class_ids": [0],
        "supported_rule_types": ("fall_zone", "polygon_intrusion"),
        "default_engine": "yolo_pose",
        "default_fps": 12.0,
        "default_confidence": 0.28,
        "default_focus_crop": False,
        "nms_iou": 0.60,
        "track_buffer": 60,
        "max_dist_norm": 1.0,
        "prefer_hd_imgsz": False,
    },
    "face_analytics": {
        "id": "face_analytics",
        "label": "Cảm xúc & Tuổi",
        "short_label": "Cảm xúc",
        "description": "Phân tích đa khuôn mặt ẩn danh (YuNet + HSEmotion 8 cảm xúc + Ước lượng nhóm tuổi & giới tính ONNX), ổn định trung vị theo từng người.",
        "allowed_classes": ("person",),
        "coco_class_ids": [0],
        "supported_rule_types": ("face_zone", "polygon_intrusion"),
        "default_engine": "face_onnx",
        "default_fps": 8.0,
        "default_confidence": 0.55,
        "default_focus_crop": False,
        "nms_iou": 0.55,
        "track_buffer": 35,
        "max_dist_norm": 1.2,
        "prefer_hd_imgsz": False,
    },
    "mixed": {
        "id": "mixed",
        "label": "Hỗn hợp",
        "short_label": "Hỗn hợp",
        "description": "Giám sát đồng thời người đi bộ và phương tiện (bãi xe, cổng kho, ngã tư).",
        "allowed_classes": ALLOWED_CLASSES,
        "coco_class_ids": [0, 1, 2, 3, 5, 7, 24],
        "supported_rule_types": ("polygon_intrusion", "tripwire_line", "speed_zone"),
        "default_engine": "yolo_hybrid",
        "default_fps": 12.0,
        "default_confidence": 0.28,
        "default_focus_crop": False,
        "nms_iou": 0.58,
        "track_buffer": 45,
        "max_dist_norm": 1.20,
        "prefer_hd_imgsz": False,
    },
}


def get_profile_spec(profile_id: str) -> dict:
    return ANALYTICS_PROFILES.get(profile_id, ANALYTICS_PROFILES["mixed"])


def infer_analytics_profile(title: str = "", scenario_type: str = "", filename: str = "") -> str:
    low = f"{scenario_type} {title} {filename}".lower()
    if any(
        kw in low
        for kw in ("cảm xúc", "cam xuc", "tuổi", "tuoi", "face", "emotion", "classroom", "lớp học", "nhân khẩu")
    ):
        return "face_analytics"
    if any(
        kw in low
        for kw in ("té ngã", "te nga", "fall", "urfall", "đột quỵ", "ngất", "bất động", "pose")
    ):
        return "fall_safety"
    if scenario_type == "parking" or "bãi xe" in low:
        return "mixed"
    if any(
        kw in low
        for kw in (
            "cao tốc",
            "cao toc",
            "vehicle",
            "traffic",
            "highway",
            "ô tô",
            "xe tải",
            "giao thông",
            "làn xe",
        )
    ):
        return "traffic"
    if any(
        kw in low
        for kw in (
            "retail",
            "warehouse",
            "người",
            "people",
            "market",
            "subway",
            "sân ga",
            "siêu thị",
            "grocery",
            "cửa hàng",
            "kho hàng",
            "công nhân",
            "văn phòng",
            "phố đi bộ",
            "quảng trường",
        )
    ):
        return "people"
    return "mixed"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class VideoProfileUpdate(StrictModel):
    analytics_profile: AnalyticsProfileId


class ZoneRuleCreate(StrictModel):
    name: str = Field(min_length=2, max_length=120)
    rule_type: Literal["polygon_intrusion", "tripwire_line", "speed_zone", "fall_zone", "face_zone"]
    points: List[Tuple[float, float]] = Field(min_length=2, max_length=12)
    target_classes: List[str] = Field(default_factory=lambda: ["person"], min_length=1)
    min_dwell_sec: float = Field(default=1.5, ge=0.0, le=60.0)
    cooldown_sec: float = Field(default=4.0, ge=0.5, le=120.0)
    real_width_m: float = Field(default=12.0, ge=1.0, le=200.0)
    real_length_m: float = Field(default=25.0, ge=1.0, le=500.0)
    speed_limit_kmh: float = Field(default=60.0, ge=5.0, le=250.0)
    color: str = Field(default="#ef4444", pattern=r"^#[0-9a-fA-F]{6}$")
    enabled: bool = True

    @field_validator("points")
    @classmethod
    def validate_points(cls, value: List[Tuple[float, float]], info):
        rule_type = info.data.get("rule_type")
        if rule_type in ("polygon_intrusion", "fall_zone", "face_zone") and len(value) < 3:
            raise ValueError("Vùng giám sát đa giác cần ít nhất 3 điểm.")
        if rule_type == "tripwire_line" and len(value) != 2:
            raise ValueError("Vạch đếm (tripwire) cần đúng 2 điểm đầu và cuối.")
        if rule_type == "speed_zone" and len(value) != 4:
            raise ValueError(
                "Vùng đo tốc độ Homography cần đúng 4 góc theo chiều kim đồng hồ (Trên-Trái → Trên-Phải → Dưới-Phải → Dưới-Trái)."
            )
        for x, y in value:
            if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
                raise ValueError("Tọa độ điểm phải được chuẩn hóa trong khoảng [0.0, 1.0].")
        return value

    @field_validator("target_classes")
    @classmethod
    def validate_classes(cls, value: List[str]):
        cleaned = []
        for cls_name in value:
            c = cls_name.strip().lower()
            if c not in ALLOWED_CLASSES:
                raise ValueError(f"Lớp đối tượng không hỗ trợ: {cls_name}")
            if c not in cleaned:
                cleaned.append(c)
        return cleaned


class StartJobInput(StrictModel):
    video_id: str = Field(min_length=3, max_length=40)
    engine: Literal[
        "yolo_hybrid",
        "yolo_hybrid_m",
        "yolo_pose",
        "face_onnx",
        "yolo_bytetrack",
        "motion_tracker",
    ] = "yolo_hybrid"
    target_fps: float = Field(default=10.0, ge=2.0, le=30.0)
    confidence_threshold: float = Field(default=0.28, ge=0.1, le=0.9)
    focus_crop: bool = True
    use_ai_summary: bool = True
