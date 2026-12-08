"""Đọc report đã train; không tự train lại khi mở lab."""
import json
from digit_dl.config import OUTPUT_DIR

def main():
    path=OUTPUT_DIR/'report.json'
    if not path.is_file():
        print("Chưa có báo cáo. Từ thư mục chặng chạy digit-dl-train trước.")
        return
    report=json.loads(path.read_text())
    print("Train/validation/test:",report['sizes'])
    print("Epoch chọn:",report['selected_epoch'],"; tiêu chí:",report['selection_metric'])
    print("CNN test accuracy/macro F1:",report['test']['accuracy'],report['test']['macro_f1'])
    print("Baseline logistic:",report['logistic_baseline_test']['accuracy'])
    print("Số lỗi test:",report['test_error_count'])
    print("Xem errors.csv và ảnh tương ứng; không suy rộng sang ảnh điện thoại.")

if __name__=='__main__': main()
