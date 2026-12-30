"""Web Sandbox thực chiến phục vụ ngay trên FastAPI (:8025/sandbox/*) cho demo, HITL và Golden Eval."""

from __future__ import annotations

SHOP_HTML = """<!doctype html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Mây Shop — Cửa hàng Công nghệ (Sandbox Mây Pilot)</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #f8fafc; color: #0f172a; }
    header { background: #0f172a; color: #fff; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; }
    header a { color: #93c5fd; text-decoration: none; font-weight: 600; margin-left: 16px; }
    .wrap { max-width: 980px; margin: 20px auto; padding: 0 20px; }
    .toolbar { display: flex; gap: 10px; flex-wrap: wrap; background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 12px; margin-bottom: 16px; }
    input, select { padding: 8px 11px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 14px; }
    button { padding: 8px 14px; border-radius: 8px; border: 0; background: #2563eb; color: #fff; font-weight: 700; cursor: pointer; font-size: 13.5px; }
    button.secondary { background: #0f172a; }
    button.danger { background: #dc2626; }
    .grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 14px; display: flex; flex-direction: column; gap: 8px; }
    .cat { font-size: 11px; font-weight: 800; color: #2563eb; text-transform: uppercase; }
    .price { font-size: 17px; font-weight: 800; color: #059669; }
    .meta { font-size: 12.5px; color: #475569; }
    .cart-bar { background: #eff6ff; border: 1px solid #93c5fd; border-radius: 12px; padding: 12px 16px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; }
    .checkout-panel { background: #fff; border: 1px solid #cbd5e1; border-radius: 14px; padding: 18px; margin-top: 16px; display: none; flex-direction: column; gap: 12px; }
    .checkout-panel.open { display: flex; }
    .form-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
    .receipt { background: #ecfdf5; border: 1.5px solid #10b981; border-radius: 12px; padding: 16px; margin-top: 14px; display: none; }
    .receipt.open { display: block; }
  </style>
</head>
<body>
  <header>
    <div><strong>Mây Shop Sandbox</strong> · Thiết bị AI &amp; Lập trình</div>
    <nav>
      <a href="/sandbox/">Cửa hàng Mây Shop</a>
      <a href="/sandbox/portal">Cổng Dịch vụ Mây Portal</a>
    </nav>
  </header>

  <main class="wrap">
    <div class="cart-bar">
      <div id="cart-status">Giỏ hàng: <strong>0 sản phẩm</strong> · Tạm tính: <strong>0 đ</strong></div>
      <button id="open-checkout-btn" type="button" class="secondary">Mở giỏ hàng &amp; Điền giao hàng</button>
    </div>

    <div class="toolbar">
      <input id="search-input" type="text" placeholder="Tìm sản phẩm (vd: bàn phím, tai nghe, laptop)..." style="flex:1; min-width:200px;" />
      <select id="category-select" aria-label="Danh mục">
        <option value="all">Tất cả danh mục</option>
        <option value="Laptop">Laptop</option>
        <option value="Bàn phím">Bàn phím</option>
        <option value="Tai nghe">Tai nghe</option>
      </select>
      <select id="sort-select" aria-label="Sắp xếp giá">
        <option value="default">Sắp xếp mặc định</option>
        <option value="asc">Giá thấp đến cao</option>
        <option value="desc">Giá cao đến thấp</option>
      </select>
      <button id="filter-btn" type="button">Áp dụng lọc</button>
    </div>

    <section id="product-grid" class="grid"></section>

    <section id="checkout-panel" class="checkout-panel">
      <h2 style="margin:0;">Thông tin giao hàng &amp; Xác nhận đơn</h2>
      <div id="checkout-summary" class="meta">Chưa có sản phẩm trong giỏ.</div>
      <div class="form-grid">
        <input id="buyer-name" type="text" placeholder="Họ tên người nhận" value="Nguyễn Minh Quân" />
        <input id="buyer-phone" type="text" placeholder="Số điện thoại" value="0909123456" />
        <input id="buyer-address" type="text" placeholder="Địa chỉ nhận hàng" value="123 Lê Lợi, Quận 1, TP.HCM" style="grid-column: span 2;" />
      </div>
      <div style="display:flex; gap:10px; justify-content:flex-end;">
        <button id="confirm-pay-btn" type="button" class="danger">Xác nhận thanh toán đơn hàng</button>
      </div>
    </section>

    <section id="order-receipt" class="receipt">
      <h3 style="margin:0 0 6px; color:#047857;">Đặt hàng thành công · Mã đơn #MP-2026-8801</h3>
      <p id="receipt-detail" style="margin:0; font-size:14px;"></p>
    </section>
  </main>

  <script>
    const PRODUCTS = [
      { id: "kb-1", name: "Bàn phím cơ Keychron K2 Pro", category: "Bàn phím", price: 2150000, rating: "4.8/5", stock: "Còn hàng" },
      { id: "kb-2", name: "Bàn phím cơ Akko 3068B Plus", category: "Bàn phím", price: 1490000, rating: "4.6/5", stock: "Còn hàng" },
      { id: "hp-1", name: "Tai nghe chống ồn Sony WH-1000XM5", category: "Tai nghe", price: 6890000, rating: "4.9/5", stock: "Còn hàng" },
      { id: "hp-2", name: "Tai nghe Soundcore Space Q45", category: "Tai nghe", price: 2450000, rating: "4.7/5", stock: "Còn hàng" },
      { id: "lt-1", name: "MacBook Air M3 16GB 512GB", category: "Laptop", price: 29900000, rating: "4.9/5", stock: "Còn hàng" },
      { id: "lt-2", name: "ThinkPad X1 Carbon Gen 12", category: "Laptop", price: 36500000, rating: "4.8/5", stock: "Còn hàng" }
    ];
    let cart = [];

    function fmtVnd(n) { return n.toLocaleString("vi-VN") + " đ"; }

    function updateCartUI() {
      const total = cart.reduce((s, p) => s + p.price, 0);
      document.getElementById("cart-status").innerHTML =
        `Giỏ hàng: <strong>${cart.length} sản phẩm</strong> · Tạm tính: <strong>${fmtVnd(total)}</strong>`;
      document.getElementById("checkout-summary").textContent = cart.length
        ? cart.map(p => `${p.name} (${fmtVnd(p.price)})`).join(" + ") + ` — Tổng cộng: ${fmtVnd(total)}`
        : "Chưa có sản phẩm trong giỏ.";
    }

    function renderProducts() {
      const q = document.getElementById("search-input").value.trim().toLowerCase();
      const cat = document.getElementById("category-select").value;
      const sort = document.getElementById("sort-select").value;
      let list = PRODUCTS.filter(p =>
        (cat === "all" || p.category === cat) &&
        (!q || p.name.toLowerCase().includes(q) || p.category.toLowerCase().includes(q))
      );
      if (sort === "asc") list = [...list].sort((a, b) => a.price - b.price);
      if (sort === "desc") list = [...list].sort((a, b) => b.price - a.price);

      const grid = document.getElementById("product-grid");
      grid.innerHTML = list.map(p => `
        <article class="card" data-product-id="${p.id}">
          <span class="cat">${p.category}</span>
          <strong>${p.name}</strong>
          <div class="price">${fmtVnd(p.price)}</div>
          <div class="meta">Đánh giá ${p.rating} · ${p.stock}</div>
          <button type="button" onclick="addToCart('${p.id}')">Thêm vào giỏ: ${p.name}</button>
        </article>
      `).join("");
    }

    window.addToCart = function(id) {
      const item = PRODUCTS.find(p => p.id === id);
      if (item) {
        cart.push(item);
        updateCartUI();
      }
    };

    document.getElementById("filter-btn").addEventListener("click", renderProducts);
    document.getElementById("category-select").addEventListener("change", renderProducts);
    document.getElementById("sort-select").addEventListener("change", renderProducts);
    document.getElementById("open-checkout-btn").addEventListener("click", () => {
      document.getElementById("checkout-panel").classList.add("open");
    });
    document.getElementById("confirm-pay-btn").addEventListener("click", () => {
      const name = document.getElementById("buyer-name").value;
      const total = cart.reduce((s, p) => s + p.price, 0);
      document.getElementById("receipt-detail").textContent =
        `Người nhận: ${name} · Số món: ${cart.length} · Tổng thanh toán: ${fmtVnd(total)} · Trạng thái: Đã xác nhận.`;
      document.getElementById("order-receipt").classList.add("open");
    });

    renderProducts();
  </script>
</body>
</html>
"""

PORTAL_HTML = """<!doctype html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Mây Portal — Bảng giá Hạ tầng AI &amp; Biểu mẫu (Sandbox)</title>
  <style>
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #f8fafc; color: #0f172a; }
    header { background: #0f172a; color: #fff; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; }
    header a { color: #93c5fd; text-decoration: none; font-weight: 600; margin-left: 16px; }
    .wrap { max-width: 920px; margin: 22px auto; padding: 0 20px; display: flex; flex-direction: column; gap: 16px; }
    .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 18px; }
    table { width: 100%; border-collapse: collapse; font-size: 14px; }
    th, td { padding: 10px 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
    th { background: #f1f5f9; }
    input, select { padding: 8px 10px; border: 1px solid #cbd5e1; border-radius: 8px; width: 100%; margin-top: 4px; }
    button { padding: 9px 16px; border-radius: 8px; border: 0; background: #dc2626; color: #fff; font-weight: 700; cursor: pointer; margin-top: 10px; }
    .done-msg { display: none; margin-top: 10px; padding: 12px; background: #ecfdf5; border: 1px solid #10b981; border-radius: 9px; color: #065f46; font-weight: 600; }
    .done-msg.open { display: block; }
  </style>
</head>
<body>
  <header>
    <div><strong>Mây Portal Sandbox</strong> · Bảng giá Cloud GPU &amp; Yêu cầu triển khai</div>
    <nav>
      <a href="/sandbox/">Cửa hàng Mây Shop</a>
      <a href="/sandbox/portal">Cổng Dịch vụ Mây Portal</a>
    </nav>
  </header>
  <main class="wrap">
    <section class="card">
      <h2 style="margin-top:0;">Bảng giá Gói Hạ tầng GPU Doanh nghiệp 2026</h2>
      <table id="pricing-table">
        <thead>
          <tr><th>Gói dịch vụ</th><th>Cấu hình GPU</th><th>Giá tháng (VNĐ)</th><th>Cam kết SLA</th></tr>
        </thead>
        <tbody>
          <tr><td>Starter API</td><td>Shared Llama 8B/70B</td><td>2.500.000 đ</td><td>99.5%</td></tr>
          <tr><td>Growth L40S</td><td>1x NVIDIA L40S 48GB</td><td>38.000.000 đ</td><td>99.9%</td></tr>
          <tr><td>Enterprise H100</td><td>2x NVIDIA H100 80GB</td><td>115.000.000 đ</td><td>99.95%</td></tr>
          <tr><td>Private VPC</td><td>Cụm chuyên dụng + Zero-Retention</td><td>185.000.000 đ</td><td>99.99%</td></tr>
        </tbody>
      </table>
    </section>

    <section class="card">
      <h3 style="margin-top:0;">Nộp yêu cầu cấp phát cụm GPU</h3>
      <label>Tên công ty <input id="company-name" type="text" placeholder="Nhập tên công ty..." /></label>
      <label style="display:block; margin-top:8px;">Chọn gói
        <select id="plan-select">
          <option value="Starter API">Starter API</option>
          <option value="Growth L40S">Growth L40S</option>
          <option value="Enterprise H100">Enterprise H100</option>
          <option value="Private VPC">Private VPC</option>
        </select>
      </label>
      <button id="submit-request-btn" type="button">Gửi yêu cầu triển khai</button>
      <div id="portal-done" class="done-msg">Đã tiếp nhận yêu cầu triển khai thành công · Mã phiếu #REQ-2026-09!</div>
    </section>
  </main>
  <script>
    document.getElementById("submit-request-btn").addEventListener("click", () => {
      const c = document.getElementById("company-name").value || "Khách hàng doanh nghiệp";
      const p = document.getElementById("plan-select").value;
      const box = document.getElementById("portal-done");
      box.textContent = `Đã tiếp nhận yêu cầu triển khai gói ${p} cho ${c} · Mã phiếu #REQ-2026-09!`;
      box.classList.add("open");
    });
  </script>
</body>
</html>
"""
