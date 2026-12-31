"""Trích xuất tín hiệu thị giác cục bộ (Offline & Online): dHash, bảng màu, HSV Histogram và phát hiện vùng vật thể."""

import io
import math
from typing import Optional

import numpy as np
from PIL import Image, ImageOps

COLOR_FAMILIES = [
    ("đỏ", "#dc2626"),
    ("cam", "#ea580c"),
    ("vàng", "#eab308"),
    ("xanh lá", "#16a34a"),
    ("xanh dương", "#2563eb"),
    ("tím", "#9333ea"),
    ("hồng", "#ec4899"),
    ("nâu", "#92400e"),
    ("trắng", "#f8fafc"),
    ("xám", "#64748b"),
    ("đen", "#111827"),
]


def open_rgb(raw_bytes: bytes) -> Image.Image:
    """Mở ảnh từ bytes và chuẩn hóa xoay EXIF về RGB."""
    with Image.open(io.BytesIO(raw_bytes)) as original:
        img = ImageOps.exif_transpose(original).convert("RGBA")
        return Image.alpha_composite(Image.new("RGBA", img.size, "white"), img).convert("RGB")


def compute_dhash(image: Image.Image) -> str:
    """Tính 64-bit Difference Hash (dHash) chống trùng ảnh đã nén/resize."""
    small = image.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.int16)
    diff = arr[:, 1:] > arr[:, :-1]
    bits = 0
    for bit in diff.flatten():
        bits = (bits << 1) | int(bool(bit))
    return f"{bits:016x}"


def dhash_similarity(hash_a: str, hash_b: str) -> float:
    """Độ tương đồng Hamming chuẩn hóa [0, 1] giữa hai dHash 64-bit."""
    if not hash_a or not hash_b:
        return 0.0
    try:
        xor = int(hash_a, 16) ^ int(hash_b, 16)
    except ValueError:
        return 0.0
    dist = bin(xor).count("1")
    return round(max(0.0, 1.0 - dist / 64.0), 4)


def _rgb_to_vi_color_name(r: int, g: int, b: int) -> str:
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    mx, mn = max(rf, gf, bf), min(rf, gf, bf)
    delta = mx - mn
    val = mx
    sat = 0.0 if mx < 1e-6 else delta / mx

    if val < 0.19:
        return "đen"
    if sat < 0.14:
        if val > 0.80:
            return "trắng"
        return "xám"

    if delta < 1e-6:
        hue = 0.0
    elif mx == rf:
        hue = 60.0 * (((gf - bf) / delta) % 6)
    elif mx == gf:
        hue = 60.0 * (((bf - rf) / delta) + 2)
    else:
        hue = 60.0 * (((rf - gf) / delta) + 4)

    if hue < 14 or hue >= 342:
        if val > 0.65 and sat < 0.58:
            return "hồng"
        if val < 0.48:
            return "nâu"
        return "đỏ"
    if hue < 42:
        if val < 0.55 and sat < 0.72:
            return "nâu"
        return "cam"
    if hue < 68:
        if val < 0.48:
            return "nâu"
        return "vàng"
    if hue < 162:
        return "xanh lá"
    if hue < 252:
        return "xanh dương"
    if hue < 302:
        return "tím"
    return "hồng"


def extract_color_signature(image: Image.Image) -> dict:
    """Trích xuất bảng 4 màu chủ đạo (hex), tên màu tiếng Việt và HSV Histogram 48 chiều."""
    thumb = image.copy()
    thumb.thumbnail((128, 128), Image.Resampling.BILINEAR)

    # 1. HSV Histogram 48 chiều (12 Hue bins x 4 S/V buckets) chuẩn hóa L2.
    hsv = np.asarray(thumb.convert("HSV"), dtype=np.uint8)
    h = hsv[:, :, 0].astype(np.int32)
    s = hsv[:, :, 1].astype(np.int32)
    v = hsv[:, :, 2].astype(np.int32)

    h_bin = np.clip((h * 12) // 256, 0, 11)
    sv_bucket = np.zeros_like(h_bin)
    sv_bucket = np.where((s < 45) & (v >= 140), 0, sv_bucket)
    sv_bucket = np.where((s < 45) & (v < 140), 1, sv_bucket)
    sv_bucket = np.where((s >= 45) & (v >= 120), 2, sv_bucket)
    sv_bucket = np.where((s >= 45) & (v < 120), 3, sv_bucket)
    bin_idx = h_bin * 4 + sv_bucket
    hist = np.bincount(bin_idx.ravel(), minlength=48).astype(np.float32)
    norm = float(np.linalg.norm(hist))
    if norm > 1e-8:
        hist = hist / norm

    # 2. Bảng 4 màu chủ đạo bằng quantization gọn nhẹ của Pillow.
    quant = thumb.quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    raw_palette = quant.getpalette() or []
    counts = sorted(quant.getcolors(maxcolors=256) or [], reverse=True)

    swatches = []
    color_names = []
    for _, color_idx in counts:
        base = color_idx * 3
        if base + 2 >= len(raw_palette):
            continue
        r, g, b = raw_palette[base], raw_palette[base + 1], raw_palette[base + 2]
        hex_code = f"#{r:02x}{g:02x}{b:02x}"
        name = _rgb_to_vi_color_name(r, g, b)
        if len(swatches) < 4:
            swatches.append(hex_code)
        if name not in color_names and len(color_names) < 4:
            color_names.append(name)

    return {
        "palette": swatches,
        "color_names": color_names,
        "color_hist": [round(float(x), 5) for x in hist.tolist()],
    }


def color_similarity(hist_a: Optional[list], hist_b: Optional[list]) -> float:
    """Cosine similarity giữa hai HSV histogram đã chuẩn hóa."""
    if not hist_a or not hist_b or len(hist_a) != len(hist_b):
        return 0.0
    a = np.asarray(hist_a, dtype=np.float32)
    b = np.asarray(hist_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom < 1e-8:
        return 0.0
    return round(float(np.clip(np.dot(a, b) / denom, 0.0, 1.0)), 4)


def _clamp_box(x: float, y: float, w: float, h: float) -> list[float]:
    x = max(0.0, min(0.95, float(x)))
    y = max(0.0, min(0.95, float(y)))
    w = max(0.05, min(1.0 - x, float(w)))
    h = max(0.05, min(1.0 - y, float(h)))
    return [round(x, 3), round(y, 3), round(w, 3), round(h, 3)]


def _box_iou(a: list[float], b: list[float]) -> float:
    ax1, ay1, aw, ah = a
    bx1, by1, bw, bh = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax1 + aw, bx1 + bw), min(ay1 + ah, by1 + bh)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = aw * ah + bw * bh - inter
    return inter / union if union > 1e-6 else 0.0


def propose_regions(image: Image.Image) -> list[dict]:
    """Phát hiện vùng vật thể nổi bật (Salient Region Proposals) bằng bản đồ năng lượng cạnh + tương phản màu."""
    small = image.convert("RGB").resize((96, 96), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32) / 255.0
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Bản đồ gradient (độ sắc nét cạnh) + sai khác màu so với viền ngoài (background prior).
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    edge_energy = gx + gy

    border_pixels = np.concatenate(
        [
            arr[:4, :, :].reshape(-1, 3),
            arr[-4:, :, :].reshape(-1, 3),
            arr[:, :4, :].reshape(-1, 3),
            arr[:, -4:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_color = np.median(border_pixels, axis=0)
    color_dist = np.linalg.norm(arr - bg_color[None, None, :], axis=2)

    saliency = 0.65 * (edge_energy / (float(edge_energy.max()) + 1e-6)) + 0.35 * (
        color_dist / (float(color_dist.max()) + 1e-6)
    )

    regions: list[dict] = [
        {"id": "full", "label": "Toàn ảnh", "box": [0.0, 0.0, 1.0, 1.0]},
    ]

    # Vùng 1: Khung bao vật thể nổi bật nhất (top 35% saliency).
    thresh = float(np.percentile(saliency, 68))
    mask = saliency >= max(thresh, 0.18)
    ys, xs = np.where(mask)
    if len(xs) >= 40:
        pad = 0.05
        x0 = max(0.0, float(xs.min()) / 96.0 - pad)
        y0 = max(0.0, float(ys.min()) / 96.0 - pad)
        x1 = min(1.0, float(xs.max() + 1) / 96.0 + pad)
        y1 = min(1.0, float(ys.max() + 1) / 96.0 + pad)
        main_box = _clamp_box(x0, y0, x1 - x0, y1 - y0)
        if 0.12 <= main_box[2] * main_box[3] <= 0.88:
            regions.append({"id": "salient_main", "label": "Vật thể chính", "box": main_box})

    # Vùng 2: Khung tiêu điểm trung tâm (hữu ích khi ảnh nhiều nền rộng).
    center_box = [0.16, 0.14, 0.68, 0.72]
    if all(_box_iou(center_box, r["box"]) < 0.78 for r in regions[1:]):
        regions.append({"id": "center_focus", "label": "Vùng trung tâm", "box": center_box})

    # Vùng 3: Quét lưới 2x2 tìm vùng phụ có năng lượng cao nhất (cho ảnh có 2+ vật thể trên bàn/cảnh).
    quads = [
        ("Vùng trái trên", [0.02, 0.02, 0.54, 0.56]),
        ("Vùng phải trên", [0.44, 0.02, 0.54, 0.56]),
        ("Vùng trái dưới", [0.02, 0.42, 0.54, 0.56]),
        ("Vùng phải dưới", [0.44, 0.42, 0.54, 0.56]),
    ]
    best_quad = None
    best_score = -1.0
    for label, qbox in quads:
        qx0, qy0 = int(qbox[0] * 96), int(qbox[1] * 96)
        qx1, qy1 = int((qbox[0] + qbox[2]) * 96), int((qbox[1] + qbox[3]) * 96)
        score = float(saliency[qy0:qy1, qx0:qx1].mean())
        if score > best_score and all(_box_iou(qbox, r["box"]) < 0.68 for r in regions[1:]):
            best_score = score
            best_quad = {"id": "salient_sub", "label": label, "box": qbox}
    if best_quad is not None and len(regions) < 4:
        regions.append(best_quad)

    return regions[:4]


def crop_image(image: Image.Image, box: Optional[list[float]]) -> Image.Image:
    """Cắt ảnh theo khung tọa độ chuẩn hóa [x, y, w, h] trong đoạn [0, 1]."""
    if not box or len(box) != 4:
        return image
    x, y, w, h = _clamp_box(*box)
    if x <= 0.005 and y <= 0.005 and w >= 0.99 and h >= 0.99:
        return image
    iw, ih = image.size
    left = max(0, int(round(x * iw)))
    top = max(0, int(round(y * ih)))
    right = min(iw, max(left + 16, int(round((x + w) * iw))))
    bottom = min(ih, max(top + 16, int(round((y + h) * ih))))
    return image.crop((left, top, right, bottom))


def crop_image_bytes(raw_bytes: bytes, box: Optional[list[float]]) -> bytes:
    """Cắt trực tiếp bytes ảnh theo khung chuẩn hóa [x, y, w, h] và xuất JPEG."""
    img = open_rgb(raw_bytes)
    cropped = crop_image(img, box)
    out = io.BytesIO()
    cropped.save(out, format="JPEG", quality=88)
    return out.getvalue()


def analyze_image_local(raw_bytes: bytes) -> dict:
    """Chạy trọn bộ phân tích thị giác cục bộ (<15ms trên CPU) cho Offline hoặc Online."""
    img = open_rgb(raw_bytes)
    color_sig = extract_color_signature(img)
    return {
        "dhash": compute_dhash(img),
        "palette": color_sig["palette"],
        "color_names": color_sig["color_names"],
        "color_hist": color_sig["color_hist"],
        "regions": propose_regions(img),
        "width": img.width,
        "height": img.height,
    }


def make_contact_sheet(
    query_bytes: bytes,
    candidate_items: list[tuple[str, str, bytes]],
) -> bytes:
    """Ghép ảnh truy vấn + tối đa 5 ứng viên thành 1 ảnh đối chiếu gọn cho VLM Re-ranker."""
    cols = min(3, len(candidate_items) + 1)
    total = 1 + len(candidate_items)
    rows = math.ceil(total / cols)
    cell_w, cell_h = 260, 260
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (248, 250, 252))

    panels = [("QUERY", query_bytes)] + [
        (f"#{idx}", raw) for idx, (_, _, raw) in enumerate(candidate_items, start=1)
    ]
    for idx, (_, raw) in enumerate(panels):
        r, c = divmod(idx, cols)
        try:
            im = open_rgb(raw)
            im.thumbnail((cell_w - 16, cell_h - 16), Image.Resampling.LANCZOS)
            ox = c * cell_w + (cell_w - im.width) // 2
            oy = r * cell_h + (cell_h - im.height) // 2
            sheet.paste(im, (ox, oy))
        except Exception:
            continue
    buf = io.BytesIO()
    sheet.save(buf, format="JPEG", quality=82)
    return buf.getvalue()
