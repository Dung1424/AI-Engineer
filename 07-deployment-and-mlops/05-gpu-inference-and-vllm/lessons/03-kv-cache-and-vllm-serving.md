# Bài 05.03 — KV Cache, PagedAttention & vLLM Continuous Batching

## 1. KV Cache hoạt động ra sao trong quá trình sinh văn bản?

LLM sinh văn bản theo từng token một (**Autoregressive**): để dự đoán token thứ 101, lớp Attention cần tương tác với vector **Key ($K$)** và **Value ($V$)** của cả 100 token trước đó.
- **Nếu không có KV Cache:** mỗi lần sinh 1 token mới phải tính lại $K, V$ cho toàn bộ lịch sử từ token 1 → độ phức tạp $O(N^2)$, chậm khủng khiếp.
- **Có KV Cache:** lưu sẵn $K, V$ của các token đã qua vào VRAM. Khi sinh token thứ 101, chỉ cần tính $Q, K, V$ cho đúng 1 token mới → biến thành bài toán đọc cache $O(N)$ cực nhanh!

Hai pha suy luận LLM mang đặc tính hoàn toàn khác nhau:
- **Prefill (đọc toàn bộ prompt):** xử lý song song toàn bộ input → quyết định **TTFT (Time To First Token)**, bị giới hạn bởi sức mạnh tính toán GPU (Compute Bound).
- **Decode (sinh từng token đầu ra):** mỗi bước chỉ sinh 1 token → quyết định **ITL (Inter-Token Latency)**, bị giới hạn bởi băng thông VRAM (Memory Bound).

## 2. Tại sao chạy `transformers.generate()` hay chết cứng khi nhiều user cùng gọi?

Khi triển khai thủ công với batch tĩnh (Static Batching):
1. **Lãng phí VRAM phân mảnh (60%–80%):** hệ thống phải cấp phát sẵn vùng nhớ liên tục cho `max_seq_len` (VD: 8.192 token) ngay cả khi user chỉ hỏi 100 token!
2. **Hiệu ứng chờ người chậm nhất:** trong 1 batch 8 người, 7 người sinh xong câu trả lời ngắn 30 token vẫn phải ngồi chờ người thứ 8 viết bài luận 1.000 token mới trả về kết quả.

**vLLM** giải quyết triệt để cả 2 nút thắt bằng 2 kỹ thuật cốt lõi:
- **PagedAttention:** chia KV Cache thành các trang nhỏ cố định (blocks, tương tự bộ nhớ ảo của hệ điều hành) — cấp phát linh hoạt tới đâu dùng tới đó, giảm phân mảnh VRAM xuống dưới 4%, tăng lượng user đồng thời lên **3×–10×**.
- **Continuous Batching (Iteration-level Scheduling):** ngay ở chu kỳ nào có 1 request vừa sinh xong `<EOS>`, request mới đang chờ được nhét ngay vào slot trống mà không cần đợi cả batch xong!

```mermaid
flowchart LR
    Q["Hàng đợi Request<br/>(nhiều user đến lệch nhịp)"] --> CB["Continuous Batching<br/>Ghép động theo từng bước sinh token"]
    CB --> PA["PagedAttention<br/>Quản lý KV Cache theo trang nhỏ"]
    PA --> OUT["Throughput cao gấp 5–10×<br/>p95 ổn định, không chờ câu dài nhất"]
```

## 3. Thực hành so sánh Static Batching vs Continuous Batching bằng Python

```python
def simulate_static_batch(output_lengths, ms_per_token=20):
    # Mọi request trong batch phải chờ request dài nhất hoàn tất
    max_len = max(output_lengths)
    finish_times = [max_len * ms_per_token for _ in output_lengths]
    return finish_times

def simulate_continuous_batch(output_lengths, ms_per_token=20):
    # Request nào xong thì trả về ngay lập tức ở đúng số token của nó
    return [length * ms_per_token for length in output_lengths]

lens = [25, 40, 60, 400]
st = simulate_static_batch(lens)
ct = simulate_continuous_batch(lens)
print("Static Batch (ms)    :", st, f"| Trung bình: {sum(st)/len(st):.0f}ms")
print("Continuous Batch (ms):", ct, f"| Trung bình: {sum(ct)/len(ct):.0f}ms")
```

## 4. Các tham số vLLM quan trọng nhất khi deploy

- `--gpu-memory-utilization 0.85`: dành 85% VRAM cho model + KV Cache, chừa 15% an toàn tránh OOM.
- `--max-model-len 8192`: đừng để mặc định 128k nếu app chỉ cần 8k — giảm `max-model-len` giúp tăng gấp nhiều lần số user chạy đồng thời.
- `--enable-prefix-caching`: tự động tái sử dụng KV Cache cho phần System Prompt chung giống nhau giữa mọi request → giảm mạnh **TTFT**!

## 5. Tự kiểm tra

**05.03A.** Pha **Prefill** và pha **Decode** lần lượt ảnh hưởng trực tiếp tới chỉ số độ trễ nào của người dùng?

**05.03B.** Hai kỹ thuật cốt lõi nào giúp `vLLM` phục vụ được nhiều user đồng thời hơn hẳn so với gọi `transformers.generate()` thuần?

---

**Đáp án ngắn:**

- **05.03A:** **Prefill** quyết định **TTFT** (thời gian chờ tới chữ đầu tiên hiện ra); **Decode** quyết định tốc độ chữ chảy ra tiếp theo (tokens/giây hay Inter-Token Latency).
- **05.03B:** **PagedAttention** (quản lý KV Cache theo khối trang chống phân mảnh VRAM) và **Continuous Batching** (lập lịch ghép/tách request theo từng bước sinh token thay vì chờ request dài nhất).
