"""Dự đoán offline bằng cùng service API, không mở cổng mạng."""
from io import BytesIO
from digit_dl.config import OUTPUT_DIR
from digit_dl.data import load_splits
from digit_dl.preprocessing import digit_to_image
from digit_dl.service import PredictionService

def main():
    path=OUTPUT_DIR/'model.pt'
    if not path.is_file():
        print("Chưa có checkpoint. Chạy digit-dl-train trước.")
        return
    splits=load_splits()
    index=splits.test[0]
    stream=BytesIO()
    digit_to_image(splits.images[index]).save(stream,format='PNG')
    result=PredictionService(path).predict_bytes(stream.getvalue())
    print("Nhãn thật:",int(splits.labels[index]),"; dự đoán:",result.label)
    print("Điểm ước lượng:",result.predicted_probability,"; phiên bản:",result.model_version)
    print("Tổng score:",sum(result.probabilities.values()))
    print("Cùng bytes qua API dùng lại service này, không train thêm.")

if __name__=='__main__': main()
