# Bài 05.05 — Augmentation hợp lệ và cách chia dữ liệu ảnh

## 1. Data Augmentation: phải giữ nguyên NHÃN thật!

**Data Augmentation** là kỹ thuật biến đổi nhẹ ảnh trong tập **Train** (dịch vài pixel, xoay nhẹ vài độ, đổi độ sáng nhẹ) để mô hình bền vững hơn và giảm overfit mà không cần chụp thêm ảnh mới.

**Quy tắc vàng:** Một phép biến đổi chỉ hợp lệ nếu **sau khi biến đổi, nhãn của bức ảnh KHÔNG ĐỔI!**

| Phép Augmentation | Hợp lệ với ảnh Chó/Mèo? | Hợp lệ với ảnh Chữ số `0..9`? | Lý do |
| --- | --- | --- | --- |
| Lật ngang (`HorizontalFlip`) | Có (mèo quay trái hay phải vẫn là mèo) | **KHÔNG!** | Số `2`, `3`, `5`, `6`, `7`, `9` khi lật ngang biến thành ký tự ngược phi tự nhiên hoặc nhầm sang số khác |
| Xoay 180° | Tùy bài toán | **KHÔNG!** | Số **`6`** xoay 180° biến thành số **`9`** — bạn đang dạy mô hình nhãn sai! |
| Xoay nhẹ ±10°, dịch 1–2 px | Có | **Có** | Chữ viết tay thực tế thường nghiêng nhẹ và lệch tâm nhẹ |

## 2. Chia dữ liệu ảnh/video: bẫy khung hình gần trùng (Near-Duplicate Leakage)

Giả sử bạn thu thập 10 đoạn video giao thông, mỗi video trích ra 300 frame (tổng 3,000 ảnh). Nếu bạn trộn ngẫu nhiên 3,000 frame rồi chia 80/20 sang Train và Test:

- Frame số `101` vào Train, frame số `102` (cách nhau đúng 0.03 giây, cùng xe, cùng ánh sáng, cùng góc camera!) vào Test.
- Mô hình chỉ cần nhớ nền cảnh là đạt accuracy ~99% giả tạo — nhưng sang một video ở ngã tư mới sẽ tụt thảm hại!

**Cách chia đúng duy nhất:** **Chia theo nhóm (`video_id`, `camera_id`, `patient_id` hoặc `writer_id`)** sao cho toàn bộ frame của cùng một video nằm trọn trong đúng 1 tập (`Train` hoặc `Val` hoặc `Test`).

```mermaid
flowchart LR
    V["10 Video gốc"] -->|"Chia theo Video ID (Group split)"| TR["6 Video → Train<br/>(áp Augmentation hợp lệ)"]
    V --> VA["2 Video → Validation<br/>(ảnh gốc, không augment)"]
    V --> TE["2 Video → Test<br/>(ảnh gốc, khóa kín)"]
```

## 3. Thực hành chạy thử bằng Python

Đoạn mã dưới đây minh họa kiểm tra rò rỉ theo `video_id` khi so sánh chia ngẫu nhiên (SAI) với chia theo nhóm video (ĐÚNG):

```python
import numpy as np

# 6 video, mỗi video có 5 frame -> tổng 30 frame
video_ids = np.repeat(np.arange(6), 5)
rng = np.random.default_rng(42)

# Cách SAI: chia ngẫu nhiên từng frame
perm = rng.permutation(len(video_ids))
train_wrong, test_wrong = set(video_ids[perm[:24]]), set(video_ids[perm[24:]])
print("Chia ngẫu nhiên frame -> video bị trùng giữa Train & Test:", sorted(train_wrong & test_wrong))

# Cách ĐÚNG: chia theo video_id trước
unique_vids = rng.permutation(np.unique(video_ids))
train_vids, test_vids = set(unique_vids[:4]), set(unique_vids[4:])
print("Chia theo video_id    -> video bị trùng giữa Train & Test:", sorted(train_vids & test_vids))
```

## 4. Liên hệ thực tế với các Repo AI

- **Repo 12 (`projects/12-video-analytics`):** Bộ thử nghiệm đánh giá tốc độ xe, phát hiện ngã và nhận diện cảm xúc luôn giữ tách biệt từng video clip khác nhau (góc camera, ánh sáng, mật độ người khác nhau) để phản ánh đúng năng lực tổng quát ngoài đời thực.

## 5. Tự kiểm tra

**05.05A.** Horizontal flip có luôn là augmentation hợp lệ cho ảnh chữ số không?

**05.05B.** Nhiều frame của cùng video có thể chia ngẫu nhiên sang cả train/test mà vẫn bảo đảm độc lập không?

---

**Đáp án ngắn:**

- **05.05A:** **Không.** Lật ngang phá hỏng hình dạng hợp lệ của các chữ số bất đối xứng như `2, 3, 5, 6, 7, 9`, làm sai bản chất dữ liệu.
- **05.05B:** **Không.** Các frame liền kề trong cùng một video gần như giống hệt nhau về bối cảnh và đối tượng, nên chia ngẫu nhiên sẽ gây rò rỉ dữ liệu giữa train và test; phải chia theo đơn vị video (`group split`).

[Mục lục phần](../README.md) · [Bài trước](../../05-images-and-cnn/lessons/04-build-a-small-cnn.md) · [Bài tiếp](../../06-transfer-learning/lessons/01-pretrained-and-transfer.md)
