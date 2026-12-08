"""Theo dấu CSV, split và thống kê học từ train."""
from ticket_ml.config import DATA_PATH, FEATURES, TARGET
from ticket_ml.data import load_dataset, split_dataset
from ticket_ml.preprocessing import build_preprocessor

def main():
    frame = load_dataset(DATA_PATH)
    splits = split_dataset(frame)
    print("Số hàng/cột:", frame.shape)
    print("Giá trị thiếu:", frame[FEATURES].isna().sum().to_dict())
    print("Số lượng nhãn:", frame[TARGET].value_counts().to_dict())
    print("Kích thước train/validation/test:", [len(splits.train), len(splits.validation), len(splits.test)])
    transform = build_preprocessor().fit(splits.train[FEATURES])
    print("Median số chỉ từ train:", transform.named_transformers_["numeric"].named_steps["imputer"].statistics_.tolist())
    print("Shape sau transform 3 hàng validation:", transform.transform(splits.validation[FEATURES].head(3)).shape)
    print("Tên cột sau biến đổi:", transform.get_feature_names_out().tolist())

if __name__ == "__main__":
    main()
