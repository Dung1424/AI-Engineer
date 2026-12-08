# Bài 08.01 — Hợp đồng và các lớp project

## Phạm vi bài thực hành

Đọc snapshot dataset từ catalog, kiểm CSV, tính USD, tạo Markdown, review đúng hash, lưu publication local. Không có upload file tùy ý, đọc URL, email, payment hoặc DB nghiệp vụ bên ngoài.

Giá/đơn vị/regions là dữ liệu giả lập để học, không là báo cáo tài chính thật. Output phải truy được snapshot và công thức code.

## Tách trách nhiệm

schemas giữ input/output; datasets cấp snapshot; tools tính/kiểm dữ liệu; executor kiểm allowlist/schema/retry/deadline. engine giữ graph/policy; repository giữ state/events/publication. api/cli lo giao thức. agent_demo là nhánh read-only riêng.

Model không sửa trực tiếp status/approval/publication. Cơ chế vẫn kiểm thử được khi không có LLM, giúp tách tính đúng số học/trạng thái khỏi hành vi model.

## Đọc kiến trúc

Mở project README, chọn request và tìm lớp tạo/đổi từng trường. Cấu trúc này được chọn cho phạm vi nhỏ để dễ học, không là bộ tên file bắt buộc cho mọi hệ AI.

## Tự làm

**08.01A.** Core có chạy khi chưa cài Ollama không?

**08.01B.** Lớp nào giữ chuyển trạng thái khác HTTP?

[Lời giải theo mã 08.01](../../WORKBOOK_ANSWERS.md).

## Mốc đủ để đi tiếp

Theo được trách nhiệm từng lớp và phạm vi dữ liệu/effect.

[Mục lục phần](../README.md) · [Bài trước](../../07-tracing-and-evaluation/lessons/04-evaluate-an-agent.md) · [Bài tiếp](../../08-report-project-and-api/lessons/02-cli-review-and-publication.md)
