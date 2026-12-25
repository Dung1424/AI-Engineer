# Bài 03 Đọc CSV và ghi JSON

**Mục tiêu:** đọc một file thật, hiểu kiểu dữ liệu nhận được và tạo báo cáo có thể đọc lại.

## File và đường dẫn

CSV là bảng lưu bằng văn bản, còn JSON là định dạng trao đổi dữ liệu có cấu trúc chuẩn giữa mọi dịch vụ API và mô hình AI.

```mermaid
flowchart LR
    CSV["scores_clean.csv<br/>(encoding='utf-8-sig', newline='')"] -->|"csv.DictReader"| ROWS["List[dict[str, str]]<br/>(Mọi cột đều là str!)"]
    ROWS -->|"Ép float & tính toán"| REP["Report dict<br/>{row_count, mean_score}"]
    REP -->|"json.dumps(..., ensure_ascii=False)"| OUT["summary.json<br/>(Tự tạo thư mục cha nếu thiếu)"]
```

Bốn chi tiết kỹ thuật nhỏ nhưng tránh được 90% lỗi đọc/ghi file thực tế:
- **`csv.DictReader` luôn trả về chuỗi (`str`):** điểm `8` trong CSV trở thành `"8"`, bắt buộc phải chuyển kiểu trước khi cộng.
- **`Path(__file__).resolve().parents[1]`:** neo đường dẫn vào vị trí file script thay vì phụ thuộc thư mục Terminal hiện tại.
- **`encoding="utf-8-sig"` và `newline=""`:** đọc sạch file UTF-8 kể cả có ký tự BOM xuất từ Excel và tránh nhảy dòng kép trên các hệ điều hành.
- **`ensure_ascii=False` trong `json.dumps`:** giữ nguyên dấu tiếng Việt dễ đọc, còn `None` của Python tự chuyển thành `null` trong JSON.

## Thực hành chạy thử ngay trong bài

```python
import csv
import io
import json

raw_csv = "id,name,score\n1,An,8\n2,Bình,6\n3,Chi,7\n"
rows = list(csv.DictReader(io.StringIO(raw_csv)))
print("Kiểu dữ liệu của score khi mới đọc từ CSV:", type(rows[0]["score"]).__name__, "->", repr(rows[0]["score"]))

scores = [float(r["score"]) for r in rows]
report = {
    "row_count": len(scores),
    "mean_score": sum(scores) / len(scores) if scores else None,
}
print("Báo cáo JSON xuất ra:")
print(json.dumps(report, indent=2, ensure_ascii=False))
```

## Quan sát ví dụ

```bash
python 03-csv-and-json/example.py
```

Chương trình in kiểu `score` là `str`, đọc 5 bản ghi và tạo `outputs/lesson03/summary.json`. Mở file kết quả: nó có `row_count=5`, `first_score=8.0`. File dữ liệu gốc được giữ nguyên.

## Bài tự làm

Hoàn thành ba hàm trong `exercises.py`. Bài này chỉ dùng `scores_clean.csv`: chưa phải xử lý dữ liệu bẩn.

- `read_csv(path)` trả danh sách `dict`; giữ điểm là chuỗi như lúc đọc.
- `build_report(records)` trả đúng hai khóa: `row_count` và `mean_score`. Với bộ sạch, kết quả là `5` và `7.0`; với danh sách rỗng, dùng `0` và `None`.
- `write_json(path, report)` tạo thư mục cha khi thiếu (`path.parent.mkdir(parents=True, exist_ok=True)`), ghi UTF-8 và không thay đổi `dict` nhận vào.

```bash
python check_exercises.py --lesson 03
```

Bạn đạt bài khi tự đọc được file JSON vừa ghi, kiểm tra con số từ CSV và giải thích được lỗi đường dẫn. Sau khi thử, xem **đáp án** (mở tab *Thực hành & đáp án* ngay trong bài) nếu cần.

[Bài tiếp theo NumPy](../04-numpy/README.md)
