<script setup lang="ts">
import type { Source, StoreInfo } from "../types";
import AppIcon from "./AppIcon.vue";
defineProps<{
  open: boolean;
  source: Source | null;
  store: StoreInfo | null;
}>();
defineEmits<{
  close: [];
  clearSource: [];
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
        <strong>{{ source.title }}</strong><small v-if="source.fixture"
          >Đơn hàng mẫu</small
        ><template v-if="source.type === 'policy'"
          ><div
            v-for="policy in source.items"
            :key="policy.id"
            class="evidence-policy"
          >
            <h3>{{ policy.title }}</h3>
            <small v-if="policy.revision"
              >Phiên bản {{ policy.revision }}</small
            >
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
            <div v-if="source.fetched_at">
              <dt>Cập nhật lúc</dt>
              <dd>
                {{
                  new Date(source.fetched_at).toLocaleString("vi-VN", {
                    timeZone: "Asia/Ho_Chi_Minh",
                  })
                }}
              </dd>
            </div>
          </dl></template
        ><small>Dữ liệu đã dùng để đối chiếu câu trả lời.</small>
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
    </div>
    <footer>
      <AppIcon name="shield" :size="14" /><span
        >Không gửi mật khẩu hoặc mã OTP.<br />Kết quả AI cần được kiểm tra khi
        sử dụng.</span
      >
    </footer>
  </aside>
</template>
