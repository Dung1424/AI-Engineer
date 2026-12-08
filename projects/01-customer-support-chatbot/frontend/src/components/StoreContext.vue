<script setup lang="ts">
import type { Source, StoreInfo, SystemInfo } from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{
  open: boolean;
  source: Source | null;
  store: StoreInfo | null;
  system: SystemInfo | null;
  copied: boolean;
}>();
defineEmits<{
  close: [];
  clearSource: [];
  sample: [code: string, email: string];
}>();
function money(value?: string) {
  return value
    ? `${new Intl.NumberFormat("vi-VN").format(Number(value))}đ`
    : "";
}
</script>
<template>
  <aside
    class="context-panel"
    :class="{ open: open }"
    aria-label="Thông tin cửa hàng và nguồn đối chiếu"
  >
    <header>
      <span>THÔNG TIN HỮU ÍCH</span
      ><button
        class="icon-button context-close"
        aria-label="Đóng thông tin"
        @click="$emit('close')"
      >
        <AppIcon name="close" :size="17" />
      </button>
    </header>
    <div class="context-scroll">
      <div class="store-card">
        <div class="store-logo">mây<span>EVERYDAY, THOUGHTFULLY.</span></div>
        <p>Những điều nhỏ,<br />được chăm chút mỗi ngày.</p>
        <span class="store-tag">CỬA HÀNG GIẢ LẬP</span>
      </div>
      <section v-if="source" class="evidence-card">
        <div class="section-title">
          <h2>Nguồn vừa sử dụng</h2>
          <button
            class="icon-button"
            aria-label="Ẩn nguồn"
            @click="$emit('clearSource')"
          >
            <AppIcon name="close" :size="14" />
          </button>
        </div>
        <strong>{{ source.title }}</strong><template
          v-if="source.type === 'policy'"
          ><div
            v-for="policy in source.items"
            :key="policy.id"
            class="evidence-policy"
          >
            <h3>{{ policy.title }}</h3>
            <p>{{ policy.content }}</p>
          </div></template
        ><template v-else
          ><p v-if="!source.found">
            Không có đơn khớp thông tin được cung cấp.
          </p>
          <dl v-else class="order-facts">
            <div>
              <dt>Trạng thái</dt>
              <dd>{{ source.status }}</dd>
            </div>
            <div>
              <dt>Sản phẩm</dt>
              <dd>{{ source.description }}</dd>
            </div>
            <div>
              <dt>Tổng đơn</dt>
              <dd>{{ money(source.total) }}</dd>
            </div>
            <div>
              <dt>Dự kiến</dt>
              <dd>{{ source.expected_delivery }}</dd>
            </div>
          </dl></template
        ><small
          >Đầu ra trực tiếp của tool, dùng để đối chiếu câu trả lời.</small
        >
      </section>
      <section class="context-section">
        <div class="section-title">
          <h2>Chính sách cửa hàng</h2>
          <AppIcon name="book" :size="16" />
        </div>
        <details
          v-for="policy in store?.policies"
          :key="policy.id"
          class="policy-item"
        >
          <summary>
            <AppIcon
              :name="
                policy.id === 'shipping'
                  ? 'box'
                  : policy.id === 'returns'
                    ? 'refresh'
                    : policy.id === 'payment'
                      ? 'shield'
                      : 'clock'
              "
              :size="16"
            />{{ policy.title }}<AppIcon name="right" :size="14" />
          </summary>
          <p>{{ policy.content }}</p>
        </details>
        <p v-if="!store" class="muted">
          Chính sách sẽ hiển thị khi kết nối backend.
        </p>
      </section>
      <section class="sample-card">
        <span class="eyebrow">THỬ MỘT TÌNH HUỐNG THẬT</span>
        <h2>Đơn hàng đang ở đâu?</h2>
        <p>
          Dùng thông tin giả lập dưới đây để kiểm tra tool tra cứu đơn hàng.
        </p>
        <button
          v-for="order in store?.sample_orders"
          :key="order.code"
          class="sample-order"
          @click="$emit('sample', order.code, order.email)"
        >
          <div>
            <strong>{{ order.code }}</strong><span>{{ order.email }}</span>
          </div>
          <AppIcon :name="copied ? 'check' : 'plus'" :size="16" /></button
        ><small>Chọn một đơn để điền câu hỏi, sau đó nhấn gửi.</small>
      </section>
      <section class="connection-card">
        <div>
          <span
            class="connection-dot"
            :class="{ connected: system?.ollama.state === 'available' }"
          ></span
          ><strong>{{
            system?.ollama.state === "available"
              ? "Ollama đã kết nối"
              : "Kết nối model local"
          }}</strong>
        </div>
        <p>
          {{ system?.ollama.message ?? "Đang kiểm tra kết nối backend…" }}
        </p>
        <details v-if="system?.ollama.state !== 'available'">
          <summary>Hướng dẫn cấu hình</summary>
          <p>
            Mở <code>backend/.env</code>, đặt
            <code>SUPPORT_OLLAMA_MODEL</code> bằng tên model đã tải có hỗ trợ
            tool calling, rồi khởi động lại backend.
          </p>
          <p>
            Trong lúc chuẩn bị model, chọn <strong>Thử luồng mẫu</strong> để
            kiểm tra ứng dụng.
          </p>
        </details>
        <a href="http://127.0.0.1:8010/api/docs" target="_blank" rel="noopener"
          >Xem tài liệu API<AppIcon name="right" :size="13"
        /></a>
      </section>
    </div>
    <footer>
      <AppIcon name="shield" :size="14" /><span
        >Không gửi mật khẩu hoặc mã OTP.<br />Kết quả AI cần được kiểm tra khi
        sử dụng.</span
      >
    </footer>
  </aside>
</template>
