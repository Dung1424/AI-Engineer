"""Tìm tài liệu bằng vector đếm từ và cosine, không gọi model hoặc API."""

from collections import Counter
import math

VOCABULARY = ("python", "data", "cooking")


def vectorize(text):
    counts = Counter(text.lower().split())
    return [counts[word] for word in VOCABULARY]


def cosine(left, right):
    left_norm = math.sqrt(sum(value ** 2 for value in left))
    right_norm = math.sqrt(sum(value ** 2 for value in right))
    if not left_norm or not right_norm:
        raise ValueError("Không tính cosine với vector 0; cần xử lý truy vấn/tài liệu này riêng.")
    return sum(a * b for a, b in zip(left, right)) / (left_norm * right_norm)


def run_case(query="python data"):
    documents = [("numpy_basics", "Tài liệu Python và dữ liệu", "python data python data"),
                 ("python_syntax", "Tài liệu cú pháp Python", "python"),
                 ("cooking_guide", "Tài liệu nấu ăn", "cooking cooking cooking")]
    query_vector = vectorize(query)
    print("Bước 1 — Thứ tự từ trong từ điển:", VOCABULARY)
    print("Bước 2 — Truy vấn:", query, "; vector:", query_vector)
    if not any(query_vector):
        raise ValueError("Truy vấn không có từ trong từ điển; chưa đủ thông tin để xếp hạng.")
    results = []
    for document_id, title, text in documents:
        vector = vectorize(text)
        score = cosine(query_vector, vector)
        results.append({"document_id": document_id, "title": title, "vector": vector, "score": score})
        print(f"Bước 3 — {title}: vector={vector}; cosine={score:.6f}")
    results.sort(key=lambda item: item["score"], reverse=True)
    print("Bước 4 — Xếp theo điểm giảm dần:", [item["title"] for item in results])
    print("Bước 5 — Đưa tài liệu đầu lên giao diện:", results[0]["title"])
    print("Đây là đếm từ để hiểu phép tính; cosine không phải xác suất nội dung đúng.")
    return {"query_vector": query_vector, "results": results}


if __name__ == "__main__":
    run_case()
