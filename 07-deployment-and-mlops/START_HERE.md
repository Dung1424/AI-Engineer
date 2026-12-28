# Bắt đầu Chặng 7 — Triển khai Production, MLOps & AI System Design

Chặng 7 giúp bạn vượt qua khoảng cách lớn nhất giữa *"chạy được trên laptop"* và *"vận hành hệ thống AI thật ổn định, an toàn, tối ưu chi phí"*.

## Kiểm tra đầu vào nhanh (5 câu tự đánh giá)

Trước khi bắt đầu, hãy tự hỏi:
1. Bạn có biết cách đóng gói ứng dụng FastAPI + Python bằng Docker mà image nhẹ dưới 500 MB và không làm lộ file `.env`?
2. Bạn có nhẩm được nhanh model `14B` dạng `Q4` cần khoảng bao nhiêu GB VRAM và vì sao `vLLM` phục vụ được nhiều user hơn gọi `transformers` trực tiếp?
3. Nếu API LLM bên thứ ba đột ngột chậm hoặc trả `429`, ứng dụng của bạn có **Fallback** và **Circuit Breaker** không?
4. Khi cần đổi model Embedding từ `384d` sang `1024d` cho hệ thống đang chạy, bạn làm thế nào để **không bị downtime**?
5. Nếu được hỏi thiết kế hệ thống **RAG 100k lượt/ngày** hoặc **Voice AI `< 800 ms`** trong 40 phút phỏng vấn, bạn đã có khung 5 bước mạch lạc chưa?

Nếu câu trả lời còn mơ hồ ở bất kỳ câu nào trên đây, hãy đi tuần tự từ **Phần 01 → Phần 08**!

## Cách học hiệu quả nhất cho Chặng 7

- **Đọc kết hợp kéo Playground:** mở **Phòng thí nghiệm Triển khai & MLOps (5 chế độ)** ngay đầu mỗi bài học để tự nhìn Docker size, VRAM, CI Gate, chi phí và SLO biến đổi.
- **Làm đủ 16 bài CodeLab Python:** mỗi phần đều có 2 bài viết code kiểm chứng thực tế ngay trong tab **Thực hành** của app học.
- **Đối chiếu trực tiếp với 12 Repo của chính bạn:** đặc biệt là `Repo 02 (RAG)`, `Repo 08 (Go CSV)`, `Repo 09 (PSI Drift)`, `Repo 10 (LangGraph HITL)`, `Repo 11 (LiveKit Voice)` và `Repo 12 (Video Vision)`.
- **Khép lại bằng [Bài luyện tập tổng hợp (WORKBOOK)](WORKBOOK.md)** trước khi đối chiếu với [Đáp án chi tiết](WORKBOOK_ANSWERS.md).
