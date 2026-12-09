"""Chứng minh đoạn cuối ghi chú dài vẫn được mã hóa bằng model thật."""

from semantic_search.config import Settings
from semantic_search.providers.encoder import LocalEncoder


def main():
    marker = "Mã đối chiếu ở đoạn cuối: trả hàng trong bảy ngày."
    body = ("Ghi chú chăm sóc cây: kiểm tra đất và ánh sáng mỗi buổi sáng. " * 50) + marker
    assert len(body) <= 4000
    entries = LocalEncoder(Settings()).index(
        "text",
        [
            {
                "id": "0" * 32,
                "title": "Ghi chú dài để kiểm chia đoạn",
                "body": body,
            }
        ],
    )
    assert len(entries) > 1, "Cần nhiều đoạn để kiểm tình huống vượt cửa sổ model."
    assert marker in entries[-1]["snippet"], "Phần cuối bị mất khỏi chỉ mục."
    assert all(len(entry["vector"]) == 384 for entry in entries)
    print(f"Đã mã hóa {len(entries)} đoạn, mỗi vector 384 chiều; giữ được nội dung cuối.")


if __name__ == "__main__":
    main()
