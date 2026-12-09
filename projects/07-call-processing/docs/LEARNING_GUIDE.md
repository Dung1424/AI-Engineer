# Học xử lý cuộc gọi từ nền tảng

Mục tiêu là hiểu được vì sao một đoạn âm thanh có thể biến thành văn bản và vì sao vẫn cần người nghe lại. Học theo bốn buổi dưới đây, mỗi buổi khoảng 45–90 phút; có thể chia nhỏ nếu mới tiếp cận.

## Buổi 1 — Máy tính lưu âm thanh như thế nào?

Âm thanh là biến thiên áp suất theo thời gian. Micro chuyển nó thành tín hiệu điện; bộ chuyển đổi lấy mẫu ở các thời điểm liên tiếp và lưu các giá trị số. Một dãy số như `[0, 120, 840, ...]` biểu diễn biên độ, chưa chứa sẵn chữ “xin chào”.

| Khái niệm | Hiểu bằng ví dụ | Dùng trong repo |
| --- | --- | --- |
| Sample rate | 16 kHz là 16.000 mẫu mỗi giây | Thống nhất đầu vào Whisper |
| Bit depth | PCM16 dùng 16 bit cho mỗi mẫu mỗi kênh | WAV sau chuẩn hóa có 2 byte/mẫu |
| Channel | Mono một kênh, stereo hai kênh | Nhận mono/stereo, đưa về mono |
| Codec | Cách mã hóa như PCM, MP3 hoặc AAC | FFmpeg giải mã codec thực tế |
| Container | Vỏ chứa dữ liệu như WAV, MP4/M4A | Phần mở rộng chưa bảo đảm nội dung hợp lệ |
| Duration | Số mẫu / sample rate | Kiểm 180 giây sau cả probe và decode |

Ví dụ 10 giây PCM16 mono 16 kHz cần khoảng `10 × 16000 × 2 = 320000` byte, chưa kể header. File MP3 10 giây có thể nhỏ hơn vì nén mất mát; chuyển sang WAV không phục hồi thông tin đã mất khi nén.

**Vì sao không đưa mọi định dạng thẳng vào model?** Mỗi file có thể có sample rate, số kênh và codec khác nhau. Chuẩn hóa giúp model nhận cùng quy ước. FFprobe đọc metadata; FFmpeg giải mã rồi đổi thành WAV mono 16 kHz. Repo kiểm lại số frame đã giải mã, không chỉ tin duration khai trong header.

Việc trộn hai kênh về mono làm mất tách biệt theo kênh. Stereo không tự đồng nghĩa “kênh 1 là khách, kênh 2 là nhân viên”. Muốn gán vai trò phải có quy ước thu âm hoặc bước xác định người nói riêng.

**Thực hành:** tải một file ngắn, xem thời lượng trên UI, dùng trình nghe tua thử. Đọc `providers/audio.py`, tìm các tham số `-ac 1`, `-ar 16000`, `pcm_s16le`. Tự trả lời: vì sao file đuôi WAV vẫn có thể bị từ chối? Vì sao không tự cắt phần dài quá 3 phút?

Đủ để đi tiếp khi bạn phân biệt được kHz với bitrate, container với codec, và giải thích được chuẩn hóa không phải khử ồn.

## Buổi 2 — Từ sóng âm đến bản chép lời

ASR là nhận dạng tiếng nói tự động: **audio → văn bản dự đoán**. Whisper dùng biểu diễn log-Mel của âm thanh, encoder học đặc trưng, decoder dự đoán token văn bản; đây là suy luận từ trọng số đã huấn luyện. Repo tải model base có sẵn rồi chạy inference, không huấn luyện từ đầu.

Không cần tự viết spectrogram hay Transformer ngay. Cần hiểu đầu vào là tín hiệu, đầu ra là giả thuyết có thể sai vì nhiễu, giọng vùng miền, số điện thoại, tên riêng hoặc từ gần âm. Chọn đúng ngôn ngữ giúp cung cấp điều kiện phù hợp; chế độ auto để model tự nhận diện nhưng cũng có thể nhầm.

Một đoạn kết quả có dạng:

```json
{"id": 0, "start": 0.0, "end": 4.5, "text": "Tôi muốn kiểm tra đơn hàng.", "flags": []}
```

`start/end` tính bằng giây, là ước lượng vị trí đoạn. Nó không phải căn chỉnh chính xác từng từ và không nói ai đang nói. `avg_logprob`/`no_speech_prob` có thể dùng làm tín hiệu cảnh báo; không nên chuyển trực tiếp thành phần trăm độ chính xác cho người dùng. Repo chỉ hiện cờ khi cần chú ý và nhắc nghe lại.

Âm thanh gần im lặng có thể khiến model sinh câu không mong muốn. Repo kiểm RMS quá thấp để trả bản chép rỗng kèm cảnh báo. Đây là ngưỡng biên độ đơn giản, chưa phải VAD tin cậy để phát hiện mọi loại tiếng nói/tiếng ồn.

**Ba khái niệm dễ lẫn:** ASR trả “nói gì”; diarization chia “ai nói lúc nào” theo speaker; speaker identification gắn giọng với người đã biết. Repo chỉ làm ASR. Không được suy ra người phụ trách từ thứ tự các đoạn.

**Thực hành:** mở mẫu tiếng Việt, đọc tham chiếu rồi chạy Whisper. Nghe “mã vận đơn”, “chiều mai” và so chữ model trả. Chuyển sang mẫu Anh, chọn tiếng Anh rồi thử. Cùng model nhưng lỗi có thể khác nhau; hai mẫu không đại diện cho toàn bộ hai ngôn ngữ.

Đủ để đi tiếp khi bạn chỉ ra được một lỗi nhận dạng và giải thích vì sao câu văn nghe trôi chảy vẫn có thể sai thông tin quan trọng.

## Buổi 3 — Vì sao cần một bước ghi chú khác?

Bản chép trả toàn bộ lời nói. Ghi chú chọn phần cần theo dõi: nội dung chính, việc định làm, điều đã thống nhất. Ví dụ “Tôi sẽ gửi email” là một ý định; không có bằng chứng email đã gửi.

| Cách tạo ghi chú | Cơ chế | Đánh đổi |
| --- | --- | --- |
| Baseline trích đoạn | TF-IDF cho các đoạn, lấy đoạn gần trung tâm của tập; từ khóa gợi nhãn việc/quyết định | Nhanh, nguyên văn, ít linh hoạt; có thể lấy ý phụ hoặc gán nhãn sai |
| Ollama tùy chọn | LLM đọc bản chép rồi sinh JSON theo schema | Diễn đạt lại được, nhưng có thể suy diễn/sai ý; phải kiểm schema và nguồn |

Baseline tính trung bình các vector TF-IDF rồi chấm mức gần với trung bình, lấy tối đa 3 đoạn và trình bày theo thời gian. Các từ “sẽ”, “gửi”, “thống nhất”, “agreed”… là tín hiệu từ khóa. Câu “tôi không đồng ý” vẫn chứa “đồng ý”: nhãn từ khóa cần người kiểm ngữ nghĩa.

Mỗi ý có `segment_id` và `quote` nguyên văn. Backend kiểm ID có tồn tại và quote nằm trong đúng đoạn. Người phụ trách/thời hạn nếu có cũng phải xuất hiện nguyên văn trong câu dẫn; baseline luôn để hai trường này null. Không có thông tin thì UI ghi **Chưa xác định**, không tự bịa tên hoặc ngày tuyệt đối từ “chiều mai”.

**Dẫn nguồn đúng chưa đủ chứng minh ý đúng.** Model vẫn có thể viết “đã gửi” nhưng trích “sẽ gửi”; validator chỉ kiểm cấu trúc và sự hiện diện của câu trích, không hiểu toàn bộ suy luận. Bản chép nguồn cũng có thể nhận dạng sai. Vì vậy quy trình là đọc ý → mở dẫn nguồn → nghe audio → hiệu chỉnh nếu cần → tạo lại ghi chú → lưu kết quả đối chiếu.

ASR và LLM là hai bước khác nhau. Ollama nhận văn bản của bản chép, không trực tiếp nghe file trong repo này. Nếu ASR sai “chiều mai” thành “chiều máy”, summary không thể được coi là nguồn sửa đúng audio.

**Thực hành:** tạo ghi chú từ tham chiếu, tạo lại từ bản Whisper, so khác biệt. Bấm citation. Thử một câu phủ định trong bản hiệu chỉnh rồi xem baseline gán nhãn; ghi lại lý do nhãn có thể sai.

Đủ để đi tiếp khi bạn giải thích được trích đoạn khác sinh văn bản thế nào và vì sao báo cáo luôn bắt đầu ở trạng thái nháp.

## Buổi 4 — Biến demo model thành ứng dụng có dữ liệu

Một hàm `transcribe()` chạy được chưa đủ. Người dùng có thể bấm hai lần, mất mạng, đóng server lúc đang chạy hoặc sửa nguồn khi báo cáo còn được xem. Repo giải quyết những tình huống này bằng các khái niệm nhỏ:

| Khái niệm | Tình huống | Cách xử lý |
| --- | --- | --- |
| Job | Nhận dạng mất nhiều giây | API nhận job, UI đọc trạng thái; không giữ request đến cuối |
| Idempotency | Mất ACK, gửi lại | Cùng `request_id` và payload trả cùng job, không chạy lần nữa |
| Revision/CAS | Hai tab cùng sửa | Chỉ ghi khi revision client khớp server; sai trả 409 |
| Snapshot | Báo cáo cũ sau khi sửa chữ | Giữ bản chép cũ, báo cáo trỏ đúng version cũ |
| Transaction | Nhiều thao tác cùng lúc | Kiểm điều kiện và ghi thay đổi trong cùng transaction ngắn |
| Timeout/interrupted | Worker treo hoặc server dừng | Dừng xử lý/ghi trạng thái rõ ràng, giữ kết quả đã lưu |

`revision` là số lần bản ghi thay đổi trạng thái dữ liệu; `current_version` là số phiên bản bản chép. Tạo job, tạo report và lưu đối chiếu tăng revision nhưng không nhất thiết tăng phiên bản bản chép. Không dùng hai số thay thế nhau.

**Thực hành:** tạo ghi chú v1 → sửa bản chép thành v2 → thấy chưa có ghi chú hiện hành → mở báo cáo v1 trong lịch sử → kiểm nó vẫn đi với nguồn v1 → tạo báo cáo từ v2. Mở hai tab cùng phiên, sửa/lưu ở tab A rồi lưu dữ liệu cũ ở B để quan sát 409 và bản nháp được giữ.

## Đánh giá tới mức nào là đủ để áp dụng?

Với bản học: biết chạy toàn luồng và nhận ra lỗi là đủ để tiếp tục repo. Với ứng dụng thực tế: cần audio đại diện, bản chép chuẩn do người kiểm, đo lỗi và kiểm riêng thông tin quan trọng như số tiền, thời gian, tên người. Có bản ghi nhiễu, giọng khác nhau, khoảng lặng và nhiều người nói.

WER dùng khoảng cách chỉnh sửa giữa reference và prediction: `(thay thế + xóa + chèn) / số đơn vị reference`. WER có thể lớn hơn 1 khi chèn nhiều. Script repo chuẩn hóa Unicode, chữ thường, bỏ dấu câu rồi tách theo khoảng trắng. Với tiếng Việt đây là các đơn vị cách bởi khoảng trắng, không phải bộ tách từ ngôn ngữ học.

WER thấp không bảo đảm đúng lịch hẹn hoặc đúng người phụ trách. Ngoài WER phải kiểm: các ý chính có được giữ, việc định làm có bị biến thành đã hoàn tất, citation đúng nguồn, và con người mất bao lâu để sửa. Xem [kết quả thật hiện có](EVALUATION.md).

## Bài kết thúc

Chọn một audio hư cấu 20–40 giây, chạy ASR, ghi ít nhất một điểm cần kiểm, hiệu chỉnh rồi tạo ghi chú. Xuất JSON và chỉ ra: phiên bản nguồn, engine, fingerprint, một citation, trạng thái đối chiếu. Vẽ lại luồng ba nhánh upload/chép lời/tóm tắt và giải thích database lưu gì ở từng bước. Làm được các việc này là nắm phần nền tảng của repo, chưa cần huấn luyện model hay dựng hạ tầng.
