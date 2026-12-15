"""Adapter OCR hai giai đoạn (PP-OCRv5 det + VietOCR cho tiếng Việt) và gom dòng bảng 2D."""

import os
import ssl
from pathlib import Path

from document_intake.config import BACKEND_ROOT
from document_intake.domain.errors import AppError

VIETOCR_WEIGHTS_URL = "https://vocr.vn/data/vietocr/vgg_seq2seq.pth"
VIETOCR_WEIGHTS_PATH = BACKEND_ROOT / "runtime" / "vietocr" / "vgg_seq2seq.pth"


def _ensure_vietocr_weights(path: Path = VIETOCR_WEIGHTS_PATH) -> Path:
    """Tải trọng số VietOCR một lần bằng HTTPS stream (hỗ trợ CA bundle proxy) khi chạy prepare-ocr."""
    if path.is_file() and path.stat().st_size > 10_000_000:
        return path
    import httpx

    path.parent.mkdir(parents=True, exist_ok=True)
    ca = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    verify = ssl.create_default_context(cafile=ca) if ca and os.path.isfile(ca) else True
    tmp = path.with_suffix(".pth.part")
    try:
        with httpx.Client(verify=verify, follow_redirects=True, timeout=120) as client:
            with client.stream("GET", VIETOCR_WEIGHTS_URL) as response:
                response.raise_for_status()
                with tmp.open("wb") as handle:
                    for chunk in response.iter_bytes(chunk_size=65536):
                        handle.write(chunk)
        tmp.replace(path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return path


class PaddleVietOCREngine:
    """Phát hiện khung chữ bằng PP-OCRv5_mobile_det và đọc dấu tiếng Việt bằng VietOCR."""

    def __init__(self, weights_path: Path):
        from paddleocr import TextDetection
        from vietocr.tool.config import Cfg
        from vietocr.tool.predictor import Predictor

        self.detector = TextDetection(model_name="PP-OCRv5_mobile_det", device="cpu")
        cfg = Cfg.load_config_from_name("vgg_seq2seq")
        cfg["weights"] = str(weights_path)
        cfg["cnn"]["pretrained"] = False
        cfg["device"] = "cpu"
        self.recognizer = Predictor(cfg)

    def predict(self, bgr_image):
        from PIL import Image

        det_results = list(self.detector.predict(bgr_image))
        if len(det_results) != 1:
            return []
        polys = det_results[0].get("dt_polys", [])
        rgb = Image.fromarray(bgr_image[:, :, ::-1])
        width, height = rgb.size
        crops = []
        boxes = []
        for poly in polys:
            xs = [float(pt[0]) for pt in poly]
            ys = [float(pt[1]) for pt in poly]
            x1 = max(0, int(min(xs)) - 2)
            y1 = max(0, int(min(ys)) - 2)
            x2 = min(width, int(max(xs)) + 2)
            y2 = min(height, int(max(ys)) + 2)
            if x2 - x1 < 4 or y2 - y1 < 4:
                continue
            crops.append(rgb.crop((x1, y1, x2, y2)))
            boxes.append([float(x1), float(y1), float(x2), float(y2)])
        if not crops:
            return [{"rec_texts": [], "rec_scores": [], "rec_boxes": []}]
        texts, probs = self.recognizer.predict_batch(crops, return_prob=True)
        return [
            {
                "rec_texts": [str(text) for text in texts],
                "rec_scores": [float(score) for score in probs],
                "rec_boxes": boxes,
            }
        ]


def create_ocr(language, allow_download: bool = False):
    os.environ["PADDLE_PDX_CACHE_HOME"] = str(BACKEND_ROOT / "runtime" / "paddlex")
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    if (BACKEND_ROOT / "runtime" / "ocr-ready.json").exists() and not allow_download:
        os.environ.setdefault("DISABLE_MODEL_SOURCE_CHECK", "True")

    if language == "vi":
        try:
            import paddleocr  # noqa: F401
            import vietocr  # noqa: F401
        except ImportError:
            pass
        else:
            try:
                if allow_download or (
                    VIETOCR_WEIGHTS_PATH.is_file()
                    and VIETOCR_WEIGHTS_PATH.stat().st_size > 10_000_000
                ):
                    weights = _ensure_vietocr_weights(VIETOCR_WEIGHTS_PATH)
                    return PaddleVietOCREngine(weights)
            except Exception as error:
                raise AppError(
                    "ocr_initialization_failed",
                    "Chưa khởi tạo được model PP-OCRv5 + VietOCR. Kiểm tra mạng/weights và xem docs/OCR_SETUP.md.",
                    503,
                ) from error

    try:
        from paddleocr import PaddleOCR
    except ImportError as error:
        raise AppError(
            "ocr_unavailable", "Chưa cài PaddleOCR. Xem docs/OCR_SETUP.md.", 503
        ) from error
    try:
        return PaddleOCR(
            lang=language,
            ocr_version="PP-OCRv3",
            device="cpu",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )
    except Exception as error:
        raise AppError(
            "ocr_initialization_failed",
            "Chưa khởi tạo được model OCR. Kiểm kết nối nguồn model/cấu hình và xem docs/OCR_SETUP.md.",
            503,
        ) from error


def _union_box(boxes):
    return [
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes),
    ]


def reconstruct_layout_lines(raw_items):
    """Gom các ô bảng cùng hàng ngang theo tọa độ (x, y) và giữ khung gọn cho trường độc lập."""
    if not raw_items:
        return []

    def sort_key(item):
        x1, y1, _x2, y2 = item["box"]
        return ((y1 + y2) / 2.0, x1)

    ordered = sorted(raw_items, key=sort_key)
    rows = []
    for item in ordered:
        x1, y1, x2, y2 = item["box"]
        yc = (y1 + y2) / 2.0
        height = max(1.0, y2 - y1)
        placed = False
        for row in rows:
            ref_yc = row["yc"]
            ref_h = row["h"]
            tolerance = 0.55 * min(height, ref_h)
            if abs(yc - ref_yc) <= max(6.0, tolerance):
                row["items"].append(item)
                # Cập nhật trung bình tung độ của hàng.
                count = len(row["items"])
                row["yc"] = ((ref_yc * (count - 1)) + yc) / count
                row["h"] = max(ref_h, height)
                placed = True
                break
        if not placed:
            rows.append({"yc": yc, "h": height, "items": [item]})

    reconstructed = []
    for row in rows:
        cells = sorted(row["items"], key=lambda item: item["box"][0])
        if len(cells) >= 4 and not any(":" in cell["text"] for cell in cells):
            # Hàng bảng (STT | Tên hàng hóa | SL | Đơn giá | Thành tiền | VAT).
            reconstructed.append(
                {
                    "text": " | ".join(cell["text"] for cell in cells),
                    "score": min(cell["score"] for cell in cells),
                    "box": _union_box([cell["box"] for cell in cells]),
                }
            )
            continue
        if (
            len(cells) == 2
            and cells[0]["text"].endswith(":")
            and ":" not in cells[1]["text"]
            and (cells[1]["box"][0] - cells[0]["box"][2]) <= max(120.0, row["h"] * 5.0)
        ):
            # Nhãn và giá trị bị tách đôi thành 2 box liền kề ngang.
            reconstructed.append(
                {
                    "text": f"{cells[0]['text']} {cells[1]['text']}",
                    "score": min(cells[0]["score"], cells[1]["score"]),
                    "box": _union_box([cells[0]["box"], cells[1]["box"]]),
                }
            )
            continue
        reconstructed.extend(cells)
    return reconstructed


def result_lines(result):
    """Chuẩn hóa dòng OCR, gom hàng bảng 2D và giữ điểm nhận dạng + tọa độ bounding box."""
    texts, scores, boxes = result["rec_texts"], result["rec_scores"], result["rec_boxes"]
    if not len(texts) == len(scores) == len(boxes):
        raise ValueError("OCR trả số dòng/điểm/tọa độ không khớp.")
    raw_items = []
    for text, score, box in zip(texts, scores, boxes):
        cleaned = str(text).replace("\n", " ").strip()
        if not cleaned:
            continue
        raw_items.append(
            {
                "text": cleaned,
                "score": float(score),
                "box": [float(value) for value in box],
            }
        )
    grouped = reconstruct_layout_lines(raw_items)
    lines = []
    position = 0
    for item in grouped:
        text = item["text"]
        lines.append(
            {
                "text": text,
                "start": position,
                "end": position + len(text),
                "score": item["score"],
                "box": item["box"],
            }
        )
        position += len(text) + 1
    return lines
