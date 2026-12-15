# Cấu hình model thật

Ứng dụng mặc định dùng Cloudflare Workers AI:
- Embedding: `@cf/baai/bge-m3` cho văn bản và câu hỏi.
- Trả lời: `@cf/qwen/qwen3.8-27b`, reasoning_effort=low, JSON schema, temperature=0, không tool và không streaming.
- Không tự đổi model/provider hay chuyển sang trích đoạn nếu lỗi.

Trong backend/.env, điền `RAG_CLOUDFLARE_ACCOUNT_ID` và `RAG_CLOUDFLARE_API_TOKEN` có quyền Workers AI. Khóa không đi vào frontend, trace hoặc log. Cấu hình model dùng RAG_CLOUDFLARE_MODEL và RAG_CLOUDFLARE_EMBEDDING_MODEL; thay model embedding phải lập lại chỉ mục.

Chỉ báo “đã cấu hình” không chứng minh token hoặc model đang dùng được. Đọc lỗi từ lần lập chỉ mục/hỏi thật: auth_error là sai quyền/token; rate_limited là giới hạn/quota; timeout là chậm hoặc lỗi mạng; invalid_grounding là output không qua kiểm nguồn. Không ghi body nhà cung cấp vào lỗi công khai.

Cloudflare nhận văn bản của các chunk khi lập chỉ mục, và câu hỏi cùng các đoạn context khi trả lời. SQLite, text trích xuất và vector lưu local. Không nên hiểu “kho riêng” là “mọi xử lý đều offline”.

Mỗi lô embedding tối đa 16 đoạn; toàn build có budget 120 giây, mỗi HTTP có timeout cấu hình. Có tối đa hai lời gọi AI đồng thời trong process, quá giới hạn trả lỗi có thể retry. Không có queue hoặc circuit breaker phân tán.

Proxy: RAG_CLOUDFLARE_PROXY_URL ưu tiên; nếu trống, đọc HTTPS_PROXY/HTTP_PROXY khi RAG_CLOUDFLARE_USE_ENVIRONMENT_PROXY=true. Chỉ nhận proxy HTTP/HTTPS, không tự nạp ALL_PROXY/SOCKS; không in URL có credential.

Adapter TF-IDF/E5/Ollama chỉ dành cho đối chứng hoặc kiểm thử. Muốn chủ động dùng API offline phải bật RAG_ALLOW_OFFLINE_MODES=true và cấu hình default tương ứng; UI chính giữ một luồng dùng thật.

Tài liệu chính thức:
- https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/
- https://developers.cloudflare.com/workers-ai/models/bge-m3/
- https://developers.cloudflare.com/workers-ai/features/json-mode/

## Profile đang dùng sau kiểm tài liệu dài

Mặc định hiện tại là Qwen 3.8 27B với reasoning_effort=low, max_completion_tokens và schema OpenAI. Profile GLM-4.7-Flash được giữ để đối chứng; Llama và Qwen là các profile tường minh, không tự đổi khi một lượt lỗi.

Lựa chọn mới ưu tiên độ đúng trong các ca điều kiện. Giá niêm yết Qwen cao hơn GLM-4.7-Flash; không coi đây là tối ưu chi phí hoặc cam kết tốc độ. Xem trang model chính thức và quota thực tế trước dùng nhiều:
- https://developers.cloudflare.com/workers-ai/models/qwen3.8-27b/
- https://developers.cloudflare.com/workers-ai/models/glm-4.7-flash/

Không tăng timeout để làm đẹp tỉ lệ thành công và không giấu lượt timeout. Báo cáo LONG_DOCUMENT_REPORT.md giữ cả các lần thử không đạt.
