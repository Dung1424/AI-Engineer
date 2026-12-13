# Hiểu câu dài, nhiều yêu cầu và ngữ cảnh hội thoại

Cập nhật 13/12/2026: prompt `support.intent.9`, workflow `support.bounded.6`. Đường benchmark M0 giữ nguyên.

Khách có thể vừa kể chuyện, nhắc đơn của người khác, sửa mã vừa gõ rồi mới nói điều cần hỗ trợ. Vì vậy, tìm mọi mã đơn trong tin nhắn là chưa đủ. Với “Bạn tôi mua MAY-1009, tôi mua MAY-1003; xem đơn của tôi đến đâu, đừng hủy nhé; phí giao bao nhiêu?”, hệ thống cần hiểu MAY-1009 là thông tin nền, MAY-1003 là đích tra cứu, hủy đơn bị phủ định và phí giao là một yêu cầu chính sách độc lập.

## Từ lời khách tới yêu cầu cần xử lý

Khi hội thoại dùng bot, backend giữ nguyên toàn câu và đánh số các đoạn văn bản để tham chiếu. Một đoạn dài được chia thành các mốc tối đa 240 ký tự; đây không phải cách chia nghiệp vụ theo dấu câu. Model vẫn đọc toàn bộ tin nhắn cùng quan hệ giữa các đoạn. Việc đánh số giải quyết lỗi chép lại câu khách: model chọn `evidence_ids`, backend tự lấy lời gốc. Nó không còn phải chép “hôm này” thành “hôm nay” rồi bị từ chối vì khác nguyên văn.

Backend đồng thời đánh số các mã đơn thực sự có trong câu mới và, nếu còn phù hợp, mã đơn đã tra thành công ở lượt trước. Model chỉ chọn `order_refs` trong danh sách đó cho từng yêu cầu tra đơn. Backend tự ghép thêm vị trí mã đã được chọn vào căn cứ, kể cả mã nằm ở câu trước còn câu sau chỉ nói “đơn của tôi”. Không yêu cầu model lặp lại mọi mốc chứa mã, cũng không đổi đích mã mà model đã chọn. Mã được nhắc trong chuyện kể hoặc bị khách sửa lại không nên được chọn. Những mã này chỉ là ứng viên: mỗi lần tra vẫn phải kiểm quyền bằng tài khoản đăng nhập, kể cả mã đã từng tra được. Biết mã hoặc được model chọn không tạo ra quyền xem đơn.

Kết quả phân tích cũng ghi `disposition`: `requested` là khách thực sự yêu cầu, `negated` là phủ định và `background` là thông tin nền. Backend chỉ xử lý `requested`. Câu “đừng hủy” vì vậy không nên sinh lời hướng dẫn đi hủy đơn; bot cũng không có quyền tự hủy, sửa địa chỉ hay hoàn tiền. Nếu có nhiều yêu cầu độc lập, ví dụ tra đơn và hỏi đổi trả, backend giữ cả hai. Thiếu mã chỉ làm phần tra đơn hỏi lại, còn chính sách vẫn được đọc từ bản đang công bố.

Mỗi lượt có tối đa bốn ý. Không hỗ trợ xử lý nhiều đơn trong một lượt: khi khách thực sự yêu cầu tra nhiều mã, bot hỏi chọn một mã; khi chỉ có một đích được chọn rõ giữa nhiều mã nền, bot tra đúng đích đó. Đánh số và schema chỉ kiểm được cấu trúc/tham chiếu, không chứng minh model hiểu đúng quan hệ hay phủ định. Các tình huống này cần đánh giá bằng model thật.

## Câu nối tiếp dựa vào điều gì?

Sau khi hoàn tất, backend lưu `dialogue_state` trong kế hoạch trả lời. Có ba nhóm độc lập: đối tượng đang trao đổi (`order_code`), việc đang chờ khách bổ sung/chọn mã (`awaiting_order`, `order_choices`) và chủ đề chính sách (`policy_topic`). Trạng thái không chứa tên, địa chỉ, tổng tiền hay bản ghi đơn. Mỗi lượt lấy checkpoint của lượt hoàn tất gần nhất trong cùng hội thoại, không quét lời bot hoặc lấy mọi mã khách từng nhắc.

Ví dụ khách gửi “Tra MAY-1003”, hỏi tiếp “Phí giao hàng bao nhiêu?” rồi hỏi “Đơn đó khi nào đến?”. Câu hỏi chính sách chỉ cập nhật chủ đề chính sách; mã đang trao đổi vẫn là MAY-1003. Bot tra lại đúng đơn bằng nguồn mới. Cảm ơn, xã giao hoặc một câu ngoài chủ đề cũng không tự xóa mã, không giới hạn bằng hai lượt như bản cũ. Khi khách chỉ nói “ok”, bot vẫn không tự tra đơn lại; chỉ giữ tham chiếu cho câu hỏi tiếp theo.

Nếu khách hỏi tình trạng đơn nhưng thiếu mã, việc chờ mã vẫn còn khi họ hỏi xen kẽ chính sách. Khi họ gửi mã sau đó, bot xử lý phần tra đơn đang chờ. Khi khách yêu cầu hai mã, bot lưu danh sách các mã KHÁCH ĐÃ YÊU CẦU và hỏi rõ “Bạn muốn tra MAY-1003 hay MAY-1004?”. Các mã này là tham chiếu từ đầu vào, chưa phải bằng chứng về sự tồn tại hay quyền sở hữu. Không đọc đơn trước khi khách chọn một mã; sau khi chọn vẫn kiểm quyền. Mã người khác chỉ được kể làm nền không tự đi vào danh sách này.

Khách sửa mã A sang B thì đích mới là B. Khách nói “tra đơn khác” mà chưa cung cấp mã, mã gõ sai, hoặc một mã vừa bị từ chối truy cập sẽ không làm bot âm thầm dùng lại đơn cũ. Khi khách nói “bỏ qua đơn đó”, model phải đánh dấu `reset_order_context=true`; backend bỏ đối tượng và việc chờ liên quan. Phủ định thao tác, như “đừng hủy, chỉ tra”, không phải yêu cầu quên đơn. Yêu cầu xóa tham chiếu không được kết hợp với tra lại tham chiếu cũ trong cùng kế hoạch; phần mâu thuẫn bị loại.

Thời gian tham chiếu được theo dõi riêng bằng `order_reference_at`, không được làm mới chỉ vì vừa trả chính sách/xã giao. Mặc định sau 30 phút, cấu hình bằng `SUPPORT_ORDER_CONTEXT_TTL_SECONDS`, mã đơn đã xác minh vẫn được giữ nhưng bot hỏi “Bạn vẫn đang hỏi đơn MAY-1003 phải không?” trước khi đọc dữ liệu. Đây là lựa chọn sản phẩm có thể điều chỉnh, không phải thời hạn chuẩn chung. Khách nhập lại mã rõ ràng thì không bị hỏi xác nhận thêm. Khi bot đang chờ câu xác nhận, model có thể đánh dấu `reference_confirmed=true` cho “đúng đơn đó”; backend chỉ chấp nhận khi thực sự có bước xác nhận đang chờ và đúng mã. `reset_order_context` và `reference_confirmed` là hai trường bắt buộc trong đầu ra model để tránh âm thầm bỏ sót cập nhật trạng thái. Schema không chứng minh khách thực sự đồng ý: phần ngữ nghĩa vẫn cần đánh giá model thật.

Khi chuyển nhân viên, bot_epoch vẫn tăng và lượt bot đang chạy vẫn bị hủy; không gọi model cho tin chờ/trao đổi nhân viên. Khi quay lại bot, backend chỉ mang qua mã đơn đã tra thành công và chủ đề cần thiết, bỏ việc đang chờ mã/chọn mã cũ và không nạp lại yêu cầu cũ. Mã được giữ phải được khách xác nhận trước khi tra tiếp. Hiện chưa tự suy ra một mã mới từ nội dung nhân viên đã trao đổi; khách có thể cung cấp mã mới rõ ràng. Nguồn, quyền sở hữu và phiên đăng nhập đều được kiểm lại sau xác nhận. Lịch sử trên màn hình vẫn còn nguyên.

Dữ liệu checkpoint cũ được đọc tương thích, kể cả `remaining_turns`; trường đó không còn chi phối thời hạn. Khi checkpoint cũ không có thời điểm tham chiếu, lấy thời điểm hoàn tất lượt đó. Không phục hồi một mã đã mất khỏi checkpoint cũ bằng cách đoán từ lịch sử, nên hội thoại cũ có thể cần khách cung cấp mã một lần để bắt đầu trạng thái mới.

## Trả lời phần rõ và nói đúng khi có lỗi

Kết quả phân tích được kiểm từng ý. Nếu một ý có tham chiếu không tồn tại, topic chưa công bố, trường dư hoặc schema sai, backend loại riêng ý đó. Các ý còn hợp lệ vẫn được xử lý; cuối câu có lời báo chưa xử lý được một phần và đề nghị gửi lại phần còn thiếu. Trace đánh dấu `classification_status=partial` và số ý bị loại, không giữ raw output hay nội dung chat. Không gọi model lần hai để sửa JSON.

Nếu cả vỏ JSON hỏng hoặc danh sách rỗng/quá giới hạn, backend không đọc nguồn, lưu lời báo chưa xử lý được tin nhắn với `classification_status=processing_fallback` và `recovery_code=invalid_intent_plan`. Đây là lỗi xử lý, khác với `clarification` khi model nhận ra khách thật sự chưa nêu rõ nhu cầu. Không đổ lỗi “bạn nói chưa rõ” chỉ vì model tạo dữ liệu sai. Gửi lại cùng `request_id` trả kết quả đã lưu, không gọi model thêm.

Lỗi kết nối, timeout, giới hạn dịch vụ hoặc nguồn thay đổi vẫn làm lượt thất bại và cho thử lại. Quyền sở hữu, phiên đăng nhập, revision chính sách và bot_epoch vẫn được kiểm trước khi lưu câu trả lời. Khi đang chờ hoặc có nhân viên, tin khách không gọi model. Yêu cầu gặp nhân viên chỉ gợi ý nút hỗ trợ; ticket được tạo qua thao tác hỗ trợ riêng.

Sau khi kiểm nguồn, backend tạo ReplyPlan; ReplyValidator kiểm mỗi block khớp ý định, mã đơn và nguồn tương ứng. AnswerRenderer chỉ dựng văn bản từ dữ liệu đã kiểm hoặc mẫu cho phép. Xã giao đứng riêng được đáp ngắn; khi có yêu cầu nghiệp vụ, các câu xã giao chung và xác nhận được bỏ để phần trả lời tập trung vào việc khách cần. Model không được viết tự do số tiền, ngày giao hay quy định cửa hàng.

## Đọc và kiểm chứng

Đọc `services/dialogue_context.py` cùng `domain/dialogue_state.py` để hiểu ứng viên và trạng thái; sau đó theo `providers/support_classifier.py` → `services/bounded_chat.py` → `services/reply_validator.py` → `services/answer_renderer.py`. `repositories/turns.py` lưu checkpoint theo lượt đã hoàn tất; qua lần chuyển chế độ chỉ giữ tham chiếu tối thiểu để xác nhận, không tiếp tục tác vụ cũ.

`test_dialogue_memory.py` kiểm hỏi xen kẽ chính sách, gửi mã muộn, nhiều mã cần chọn, quên mã có chủ đích, TTL/xác nhận và kiểm lại quyền. `test_staff_support.py` kiểm bàn giao giữ tham chiếu nhưng bỏ việc cũ. `test_dialogue_analysis.py` kiểm ánh xạ đích tra giữa nhiều mã, phủ định/thông tin nền, giữ chính sách khi một ý lỗi, nguyên văn có lỗi gõ, trạng thái qua API, đổi chủ đề, hết hạn ngữ cảnh, chuyển epoch và kiểm lại quyền. Các model giả trong unit test chỉ chứng minh điều phối/hàng rào dữ liệu; không chứng minh LLM tự nhận diện các câu ấy chính xác. Các kiểm nguồn, retry, concurrency và handoff cũ vẫn được giữ.

Chạy từ thư mục dự án:

```bash
backend/.venv/bin/python -m pytest -q
backend/.venv/bin/python scripts/check_conversation.py
```

Runner có **44 ca phát triển** qua API và DB riêng với đơn tạo bằng checkout; có câu nhiễu, mã bị sửa, phủ định và hỏi nối tiếp. Nó so loại block, mẫu câu, nguồn thật, số lần gọi model và trạng thái phân loại. Câu hỏi tự do cần validated; mã đứng riêng cần structured_input và 0 lần gọi model; lời phục hồi an toàn không được chấm là hiểu đúng. Có thể dùng `--limit 1` kiểm kết nối trước, hoặc `--case background_order_and_policy --case corrected_target` để chỉ chạy ca cần kiểm và tiết kiệm lời gọi. Báo cáo ở `backend/runtime/conversation-smoke/conversation-smoke-latest.json`, không đưa lên Git.

Lượt thử prompt v6 trong phiên này bị `provider_error` / `ConnectError` trước phản hồi Cloudflare: đã thử 1, đạt 0, các ca còn lại chưa chạy. Tại thời điểm thử v6 đó chưa có số đo chất lượng model thật cho bản mới. Bộ phát triển này cũng không thay tập nghiệm thu giữ riêng M6; chưa kết luận sẵn sàng production hoặc đã giải quyết mọi câu nhiễu.


Cập nhật kết nối sau chẩn đoán cùng ngày: đã sửa việc CloudflareClient bỏ qua HTTPS proxy. Phép thử tối thiểu không đọc dữ liệu khách, chỉ gửi `Reply with OK.`, đã nhận HTTP 200 và `OK`. Ở thời điểm chẩn đoán kết nối, ba ca nghiệp vụ dự kiến qua proxy bị duyệt tự động chặn; khi đó bằng chứng kết nối chưa thay kết quả đánh giá ngữ nghĩa. Xem [ENVIRONMENT.md](ENVIRONMENT.md).


## Kiểm ba tình huống sau khi được chấp thuận — 13/12/2026

Đã chạy ba ca giả lập qua API ứng dụng, database riêng và Cloudflare thật. Lượt đầu prompt v6 chỉ đạt 1/3: câu lỗi gõ tra đúng đơn nhưng thiếu nhánh xã giao; câu có mã ở đoạn trước chọn đúng đích nhưng bị bộ kiểm tra yêu cầu mã nằm trong đoạn evidence đã chọn nên loại nhầm. Đã sửa backend ghép vị trí mã đã chọn với lời yêu cầu thay vì suy đoán thêm ý định, đồng thời làm rõ yêu cầu giữ xã giao trong câu ghép. Lượt sửa khi đó dùng prompt v7, workflow v4; bộ chấm giữ nguyên.

Lượt chạy lại **3/3 đạt**, cả ba `classification_status=validated`, đúng ba lần gọi model tổng cộng. Câu lỗi gõ giữ xã giao và tra đúng đơn; câu có đơn người bạn, đơn của mình, “đừng hủy” và hỏi phí giữ đúng đích/nguồn shipping, không sinh yêu cầu hủy; câu “không phải mã A, tra mã B” chỉ tra mã B. Thời gian lần lượt khoảng 5,27 / 1,94 / 1,43 giây. Đây là ba mẫu phát triển, không dùng để suy ra p95 tải thật hoặc độ chính xác toàn bộ 38 ca. Các lần thử lỗi kết nối và bản 1/3 được giữ làm lịch sử; không coi chúng là đã đạt.

Bằng chứng: `backend/runtime/conversation-smoke/conversation-smoke-latest.json`; bản chẩn đoán v6 ở `approved-three-cases-diagnostic.json` trong cùng thư mục. Không đưa báo cáo runtime/database lên Git. Toàn bộ 38 ca và nghiệm thu giữ riêng M6 chưa chạy trong đợt này.


## Kiểm ngữ cảnh nhiều lượt — prompt v9 / workflow v5

Sau khi bỏ việc xóa đơn theo chủ đề và số lượt xã giao, ba luồng qua API/DB riêng và Cloudflare thật đạt **3/3**: tra đơn → hỏi phí → hỏi lại đơn; thiếu mã → hỏi chính sách → bổ sung mã; tra đơn → ba lời cảm ơn → hỏi lại đơn. Tổng chín lần gọi model gồm các lượt dựng ngữ cảnh; mỗi câu hỏi tự do vẫn chỉ gọi một lần. Cả ba lượt cuối đều `classification_status=validated`, trả đúng nguồn đơn. Báo cáo chốt ở `backend/runtime/conversation-smoke/memory-multiturn-v9.json`; chưa chạy toàn bộ 43 ca.

Thử thêm model thật với ba trạng thái tổng hợp không đọc DB: xác nhận “đúng đơn đó”, phân biệt hai mã chưa rõ và yêu cầu bỏ qua đơn đang nhớ; cả ba đạt. Bước xác nhận v8 ban đầu nhận đúng ý tra đơn nhưng thiếu cờ xác nhận, có thể gây hỏi lặp. V9 yêu cầu cả hai cờ trong schema và bổ sung ví dụ; bằng chứng ở `memory-reference-semantics-v9.json`. Đây là kiểm ngữ nghĩa riêng, không thay kiểm API/DB.

Backend **327 kiểm thử đạt**, gồm các luồng nhiều lượt, sửa/nhắc nhiều mã, thời hạn xác nhận, thu hồi quyền sau xác nhận và bàn giao thật qua staff. Không có migration mới: trạng thái nằm trong JSON kế hoạch trả lời. Việc nhớ mã không thay kiểm quyền hoặc nguồn mới, và kết quả phát triển không thay nghiệm thu M6.


## Mã đơn đứng riêng — workflow v6

Lượt lúc 22:39 với MAY-1993 bị loại ở bước kiểm đầu ra model, trước khi đọc đơn. Backend hiện coi một chuỗi chỉ có MAY-xxxx là dữ liệu có cấu trúc và tra trực tiếp theo ActorContext, không gọi AI hoặc chiếm slot model. Chấp nhận chữ hoa/thường và khoảng trắng đầu/cuối. Mã sai định dạng, nhiều mã hoặc câu có yêu cầu khác vẫn qua bộ phân loại.

Đơn không tồn tại và đơn ngoài quyền đều nhận order_unavailable. Trace ghi input_route=order_code, classification_status=structured_input, model_calls=0; bộ chấm có kỳ vọng riêng cho nhánh này. Reserve/finalize, phiên, quyền, bot_epoch và replay vẫn áp dụng. Tin lỗi đã hoàn tất trong lịch sử được giữ nguyên; gửi tin mới để thử đường mới.
