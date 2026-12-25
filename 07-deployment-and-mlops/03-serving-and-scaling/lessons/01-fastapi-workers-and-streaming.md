# Bài 03.01 — FastAPI Workers, Async/Sync & Streaming phản hồi AI

## 1. Bẫy "Tăng nhiều Worker → Chết tràn RAM (OOM)" ở dịch vụ AI

Với web CRUD bình thường, mỗi Uvicorn worker chỉ tốn ~40 MB RAM nên chạy 4–8 worker rất nhẹ nhàng. **Với dịch vụ AI thì hoàn toàn khác!**

- Mỗi worker là một **tiến trình Python độc lập** — nên mỗi worker sẽ tự nạp riêng một bản sao trọng số model (YOLO, ONNX, Embedding) vào RAM!
- Ví dụ: model nặng `650 MB` → chạy `8` worker = `8 × 650 MB = 5.2 GB RAM` ngay lúc khởi động (chưa tính activation khi xử lý request!), làm container `4 GB` bị hệ điều hành **OOMKill** ngay lập tức!

> **Kéo thử trực tiếp ở Phòng thí nghiệm Triển khai & MLOps bên trên:** mở tab **Workers & Chi phí**, kéo số **Uvicorn Workers** từ `1` lên `8` để thấy cảnh báo tràn RAM (OOM) bật lên ngay lập tức!

## 2. Đừng chặn vòng lặp `async` (Event Loop Blocking) khi gọi Model CPU/Sync!

```mermaid
flowchart LR
    REQ["10 Request đồng thời vào FastAPI"] -->|"SAI: async def gọi trực tiếp model.predict() nặng CPU"| BLK["Event Loop bị TREO cứng!<br/>9 người kia phải chờ tuần tự"]
    REQ -->|"ĐÚNG: def thường hoặc asyncio.to_thread() / Worker queue"| OK["Event Loop vẫn tự do nhận /health, WebSocket & streaming!"]
```

- Với LLM có độ trễ 3–10 giây, luôn ưu tiên **SSE / WebSocket Streaming** (trả từng token đầu tiên sau `300–600ms` — tối ưu chỉ số **TTFT: Time To First Token**) thay vì bắt người dùng nhìn màn hình trắng 8 giây rồi mới bung cả đoạn văn!

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây tính số worker tối đa an toàn theo giới hạn RAM container (luôn chừa tối thiểu 30% RAM đệm cho activation và hệ điều hành):

```python
def max_safe_workers(container_ram_mb: int, model_ram_mb: int, headroom_ratio: float = 0.30) -> int:
    usable_mb = container_ram_mb * (1.0 - headroom_ratio)
    return max(1, int(usable_mb // model_ram_mb))


for ram_gb, model_mb in [(2, 650), (4, 650), (8, 650), (8, 1800)]:
    w = max_safe_workers(ram_gb * 1024, model_mb)
    print(f"Container {ram_gb}GB RAM | Model {model_mb:4d}MB/worker -> tối đa an toàn: {w} worker(s)")
```

## 4. Tự kiểm tra

**03.01A.** Vì sao tăng số lượng Uvicorn worker lên quá cao ở dịch vụ nạp model cục bộ rất dễ gây lỗi OOMKill?

**03.01B.** Điều gì xảy ra nếu bạn gọi một hàm suy luận CPU nặng đồng bộ trực tiếp bên trong `async def` của FastAPI?

---

**Đáp án ngắn:**

- **03.01A:** Vì mỗi worker là một tiến trình độc lập sẽ nạp một bản sao trọng số model riêng vào RAM, làm tổng bộ nhớ nhân lên theo số worker và nhanh chóng vượt giới hạn RAM của container.
- **03.01B:** Nó sẽ **chặn đứng (block) Event Loop** của worker đó, khiến mọi request khác (kể cả `/health` hay các kết nối WebSocket đang mở) bị treo chờ cho đến khi hàm suy luận chạy xong.

[Mục lục phần](../README.md) · [Bài trước](../../02-ci-cd-and-testing/lessons/03-smoke-tests-and-release-safety.md) · [Bài tiếp](../../03-serving-and-scaling/lessons/02-serving-models-and-resource-limits.md)
