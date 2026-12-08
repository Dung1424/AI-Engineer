"""Dùng bundle đã train để dự đoán offline bằng cùng service của API."""
from ticket_ml.config import OUTPUT_DIR
from ticket_ml.schemas import PredictionRequest
from ticket_ml.service import PredictionService

def main():
    path = OUTPUT_DIR / "model.joblib"
    if not path.exists():
        print("Chưa có artifact. Từ thư mục chặng, chạy ticket-ml-train trước.")
        return
    service = PredictionService(path)
    result = service.predict(PredictionRequest(message_length=250, previous_contacts=2, channel="email", customer_tier="standard"))
    print("Điểm xác suất ước lượng:", result.predicted_probability)
    print("Ngưỡng lưu trong bundle:", result.threshold, "; nhãn:", result.needs_follow_up)
    print("Phiên bản:", result.model_version)
    print("API dùng cùng PredictionService, không fit lại model trong predict.")

if __name__ == "__main__":
    main()
