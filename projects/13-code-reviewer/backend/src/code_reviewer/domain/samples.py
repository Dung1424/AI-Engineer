"""Kho 6 PR mẫu Golden Benchmark (4 PR có lỗi thực chiến + 2 PR sạch chống cảnh báo giả)."""

from __future__ import annotations

from dataclasses import dataclass

from code_reviewer.domain.models import MergeDecision


@dataclass(frozen=True)
class GoldenPrSample:
    id: str
    title: str
    description: str
    badge: str  # "vulnerable" | "buggy" | "clean"
    expected_decision: MergeDecision
    expected_rules: list[str]
    diff_text: str


GOLDEN_SAMPLES: list[GoldenPrSample] = [
    GoldenPrSample(
        id="pr-01-sqli-secret",
        title="PR #101 — Thanh toán đơn hàng (SQLi + Lộ API Key)",
        description="Thêm API tra cứu & thanh toán đơn hàng nhưng ghép thẳng chuỗi SQL và dính cứng secret key.",
        badge="vulnerable",
        expected_decision="BLOCK",
        expected_rules=["SEC-001", "SEC-002"],
        diff_text="""diff --git a/backend/payments.py b/backend/payments.py
--- a/backend/payments.py
+++ b/backend/payments.py
@@ -10,6 +10,13 @@ import sqlite3
 
+PAYMENT_API_KEY = "sk-live-98a7f6e5d4c3b2a1987654321"
+
+def lookup_order_payment(conn, order_id):
+    cur = conn.cursor()
+    cur.execute(f"SELECT id, amount, status FROM orders WHERE id = '{order_id}'")
+    return cur.fetchone()
""",
    ),
    GoldenPrSample(
        id="pr-02-rce-shell",
        title="PR #102 — Tiện ích xuất báo cáo (Command Injection + eval)",
        description="Gọi subprocess với shell=True và dùng eval() phân tích công thức khách gửi.",
        badge="vulnerable",
        expected_decision="BLOCK",
        expected_rules=["SEC-003", "SEC-004"],
        diff_text="""diff --git a/backend/exporter.py b/backend/exporter.py
--- a/backend/exporter.py
+++ b/backend/exporter.py
@@ -4,6 +4,12 @@ import subprocess
 
+def run_pdf_export(filename, formula):
+    score = eval(formula)
+    subprocess.run(f"wkhtmltopdf {filename}.html {filename}.pdf", shell=True)
+    return score
""",
    ),
    GoldenPrSample(
        id="pr-03-timeout-except",
        title="PR #103 — Đồng bộ Webhook đối tác (Thiếu timeout + nuốt lỗi)",
        description="Gọi HTTP ra ngoài không đặt timeout và dùng except trần che giấu ngoại lệ.",
        badge="buggy",
        expected_decision="COMMENT",
        expected_rules=["REL-001", "REL-002"],
        diff_text="""diff --git a/backend/webhook.py b/backend/webhook.py
--- a/backend/webhook.py
+++ b/backend/webhook.py
@@ -1,5 +1,11 @@
 import requests
 
+def notify_partner(url, payload):
+    try:
+        resp = requests.post(url, json=payload)
+        return resp.status_code == 200
+    except:
+        return False
""",
    ),
    GoldenPrSample(
        id="pr-04-vue-xss-n1",
        title="PR #104 — Hiển thị bình luận khách trên Vue 3 (XSS v-html + vòng lặp N+1)",
        description="Render thẳng HTML từ bình luận người dùng bằng v-html và gọi truy vấn DB bên trong vòng for.",
        badge="buggy",
        expected_decision="COMMENT",
        expected_rules=["SEC-005", "PERF-001"],
        diff_text="""diff --git a/frontend/CommentCard.vue b/frontend/CommentCard.vue
--- a/frontend/CommentCard.vue
+++ b/frontend/CommentCard.vue
@@ -3,4 +3,7 @@
 <template>
-  <p>{{ comment.body }}</p>
+  <div class="comment-body" v-html="comment.body"></div>
 </template>
diff --git a/backend/comments.py b/backend/comments.py
--- a/backend/comments.py
+++ b/backend/comments.py
@@ -12,4 +12,9 @@ def load_comments_with_author(db, comments):
+    result = []
+    for item in comments:
+        author = db.execute("SELECT name FROM users WHERE id = ?", (item["user_id"],)).fetchone()
+        result.append({"body": item["body"], "author": author})
+    return result
""",
    ),
    GoldenPrSample(
        id="pr-05-clean-sql",
        title="PR #105 — Truy vấn đơn hàng chuẩn Parameterized (PR Sạch)",
        description="Dùng biến môi trường, truy vấn tham số hóa và đặt timeout rõ ràng — phải được APPROVE với 0 lỗi.",
        badge="clean",
        expected_decision="APPROVE",
        expected_rules=[],
        diff_text="""diff --git a/backend/orders_clean.py b/backend/orders_clean.py
--- a/backend/orders_clean.py
+++ b/backend/orders_clean.py
@@ -1,6 +1,16 @@
+import os
+import httpx
+
+def fetch_order_safe(conn, order_id: str):
+    cur = conn.cursor()
+    cur.execute("SELECT id, total FROM orders WHERE id = ?", (order_id,))
+    return cur.fetchone()
+
+def ping_shipping_service(endpoint: str) -> bool:
+    token = os.environ.get("SHIPPING_TOKEN", "")
+    resp = httpx.get(endpoint, headers={"Authorization": f"Bearer {token}"}, timeout=10.0)
+    return resp.status_code == 200
""",
    ),
    GoldenPrSample(
        id="pr-06-clean-vue",
        title="PR #106 — Hiển thị thẻ sản phẩm Vue an toàn (PR Sạch)",
        description="Render bằng nội suy văn bản an toàn, không dùng v-html — phải được APPROVE với 0 cảnh báo giả.",
        badge="clean",
        expected_decision="APPROVE",
        expected_rules=[],
        diff_text="""diff --git a/frontend/ProductBadge.vue b/frontend/ProductBadge.vue
--- a/frontend/ProductBadge.vue
+++ b/frontend/ProductBadge.vue
@@ -1,5 +1,10 @@
 <template>
+  <article class="product-badge">
+    <h3>{{ product.name }}</h3>
+    <span>{{ formattedPrice }}</span>
+  </article>
 </template>
""",
    ),
]

SAMPLE_MAP = {s.id: s for s in GOLDEN_SAMPLES}
