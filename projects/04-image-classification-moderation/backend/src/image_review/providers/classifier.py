"""Inference từ trọng số local đã kiểm hash; không tải model trong request."""

from pathlib import Path

from image_review.domain.schemas import Classification, Prediction
from image_review.providers.bundles import file_sha256

MODEL_NAME = "mobilenet_v3_small / IMAGENET1K_V1"
WEIGHT_NAME = "mobilenet_v3_small-047dcff4.pth"
WEIGHT_URL = "https://download.pytorch.org/models/" + WEIGHT_NAME
WEIGHT_SHA256 = "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"

VIETNAMESE_LABELS = {
    "boathouse": "Nhà thuyền",
    "brain coral": "San hô não",
    "sea urchin": "Cầu gai",
    "croquet ball": "Bóng croquet",
    "gong": "Cồng chiêng",
    "pinwheel": "Chong chóng",
    "loupe": "Kính lúp",
    "binoculars": "Ống nhòm",
    "artichoke": "Atisô",
    "honeycomb": "Tổ ong",
    "mushroom": "Nấm",
    "custard apple": "Mãng cầu",
    "sea anemone": "Hải quỳ",
    "daisy": "Hoa cúc",
    "flowerpot": "Chậu hoa",
    "rose hip": "Quả tầm xuân",
    "monastery": "Tu viện",
    "palace": "Cung điện",
    "castle": "Lâu đài",
    "church": "Nhà thờ",
    "bell cote": "Tháp chuông",
    "fountain": "Đài phun nước",
    "patio": "Sân hiên",
    "tile roof": "Mái ngói",
    "greenhouse": "Nhà kính",
    "lakeside": "Bờ hồ",
    "valley": "Thung lũng",
    "mountain tent": "Lều leo núi",
    "alp": "Núi cao",
    "seashore": "Bờ biển",
    "sandbar": "Bãi cát",
    "volcano": "Núi lửa",
    "promontory": "Mũi đất",
    "coral reef": "Rạn san hô",
    "tabby": "Mèo vằn",
    "tiger cat": "Mèo vằn hổ",
    "Persian cat": "Mèo Ba Tư",
    "Egyptian cat": "Mèo Ai Cập",
    "Siamese cat": "Mèo Xiêm",
    "tiger": "Hổ",
    "golden retriever": "Chó Golden Retriever",
    "Labrador retriever": "Chó Labrador",
    "German shepherd": "Chó chăn cừu Đức",
    "pug": "Chó pug",
    "beagle": "Chó beagle",
    "sports car": "Ô tô thể thao",
    "cab": "Taxi",
    "minivan": "Xe đa dụng",
    "ambulance": "Xe cứu thương",
    "fire engine": "Xe cứu hỏa",
    "school bus": "Xe buýt trường học",
    "airliner": "Máy bay chở khách",
    "bicycle-built-for-two": "Xe đạp đôi",
    "espresso": "Cà phê espresso",
    "cup": "Cốc",
    "coffee mug": "Cốc cà phê",
    "pizza": "Pizza",
    "cheeseburger": "Bánh burger",
    "ice cream": "Kem",
    "banana": "Chuối",
    "orange": "Cam",
    "lemon": "Chanh vàng",
    "strawberry": "Dâu tây",
    "pineapple": "Dứa",
    "pomegranate": "Lựu",
    "Granny Smith": "Táo xanh",
    "broccoli": "Súp lơ xanh",
    "head cabbage": "Bắp cải",
    "cauliflower": "Súp lơ trắng",
    "desktop computer": "Máy tính để bàn",
    "laptop": "Máy tính xách tay",
    "notebook": "Máy tính xách tay",
    "cellular telephone": "Điện thoại di động",
    "bookcase": "Kệ sách",
    "library": "Thư viện",
    "bookshop": "Hiệu sách",
    "studio couch": "Ghế sofa",
    "rocking chair": "Ghế bập bênh",
    "dining table": "Bàn ăn",
    "red fox": "Cáo đỏ",
    "zebra": "Ngựa vằn",
    "African elephant": "Voi châu Phi",
    "Indian elephant": "Voi châu Á",
    "lion": "Sư tử",
    "giant panda": "Gấu trúc lớn",
    "bee": "Ong",
    "ladybug": "Bọ rùa",
    "dragonfly": "Chuồn chuồn",
    "monarch": "Bướm vua",
    "admiral": "Bướm đô đốc",
    "cabbage butterfly": "Bướm trắng",
    "sulphur butterfly": "Bướm vàng",
    "ringlet": "Bướm mắt nhẫn",
}


def weight_status(directory):
    path = Path(directory) / WEIGHT_NAME
    if not path.is_file():
        return None
    digest = file_sha256(path)
    return digest if digest == WEIGHT_SHA256 else None


def classify(image, directory):
    digest = weight_status(directory)
    if not digest:
        return Classification(
            status="unavailable",
            model=MODEL_NAME,
            message="Chưa có trọng số phân loại hợp lệ. Chạy image-review prepare-model theo hướng dẫn.",
        )
    try:
        import torch
        from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

        torch.set_num_threads(2)
        weights = MobileNet_V3_Small_Weights.IMAGENET1K_V1
        model = mobilenet_v3_small(weights=None)
        state = torch.load(Path(directory) / WEIGHT_NAME, map_location="cpu", weights_only=True)
        model.load_state_dict(state, strict=True)
        model.eval()
        batch = weights.transforms()(image).unsqueeze(0)
        with torch.inference_mode():
            scores, indexes = model(batch).softmax(dim=1)[0].topk(5)
        predictions = []
        for score, index in zip(scores.tolist(), indexes.tolist()):
            label = weights.meta["categories"][index]
            predictions.append(
                Prediction(
                    class_id=index,
                    label=label,
                    display_label=VIETNAMESE_LABELS.get(label, f"Lớp ImageNet #{index}"),
                    score=score,
                )
            )
        return Classification(
            status="ready",
            model=MODEL_NAME,
            fingerprint=digest,
            predictions=predictions,
            message="Top 5 lớp trong bộ ImageNet; điểm softmax không phải bảo đảm dự đoán đúng.",
        )
    except Exception:
        return Classification(
            status="error",
            model=MODEL_NAME,
            fingerprint=digest,
            message="Không chạy được model phân loại. Kiểm phiên bản PyTorch và bundle local.",
        )
