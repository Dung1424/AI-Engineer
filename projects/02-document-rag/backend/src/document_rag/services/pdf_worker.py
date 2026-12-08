"""Worker đọc PDF có chữ; không nhập main app hoặc truy cập database."""

import json
import sys
from io import BytesIO

from pypdf import PdfReader


def main():
    data = sys.stdin.buffer.read(3 * 1024 * 1024 + 1)
    if len(data) > 3 * 1024 * 1024:
        return 1
    try:
        reader = PdfReader(BytesIO(data), strict=True)
        if reader.is_encrypted or not 1 <= len(reader.pages) <= 20:
            return 1
        pages = []
        count = 0
        for page in reader.pages:
            contents = page.get_contents()
            if contents is not None and len(contents.get_data()) > 2 * 1024 * 1024:
                return 1
            text = page.extract_text() or ""
            count += len(text)
            if count > 200000:
                return 1
            pages.append(text)
        sys.stdout.buffer.write(json.dumps({"pages": pages}, ensure_ascii=False).encode("utf-8"))
        return 0
    except Exception:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
