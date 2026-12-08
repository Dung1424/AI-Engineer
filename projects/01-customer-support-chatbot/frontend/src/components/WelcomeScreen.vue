<script setup lang="ts">
import AppIcon from "./AppIcon.vue";
defineProps<{ hasConversation: boolean }>();
defineEmits<{ query: [value: string]; start: [provider: "ollama" | "demo"] }>();
const suggestions = [
  {
    icon: "box",
    title: "Đơn hàng của tôi",
    subtitle: "Tra trạng thái với mã và email",
    query: "Tôi muốn kiểm tra đơn hàng của mình.",
  },
  {
    icon: "refresh",
    title: "Chính sách đổi trả",
    subtitle: "Điều kiện và thời gian hỗ trợ",
    query: "Chính sách đổi trả của cửa hàng như thế nào?",
  },
  {
    icon: "shield",
    title: "Giao hàng & thanh toán",
    subtitle: "Phí vận chuyển và cách thanh toán",
    query: "Phí giao hàng và điều kiện miễn phí là gì?",
  },
];
</script>
<template>
  <div class="welcome">
    <div class="welcome-symbol">
      <AppIcon name="spark" :size="34" /><span></span>
    </div>
    <span class="eyebrow">MỘT CHÚT HỖ TRỢ, THẬT NHIỀU AN TÂM</span>
    <h2>Chào bạn, mình là Mây<span>Hôm nay mình giúp gì được bạn?</span></h2>
    <p>
      Mình ở đây để giúp bạn tra cứu đơn hàng,<br class="desktop-break" />tìm
      hiểu chính sách và kết nối với nhân viên hỗ trợ.
    </p>
    <div class="suggestion-grid">
      <button
        v-for="item in suggestions"
        :key="item.title"
        class="suggestion-card"
        @click="$emit('query', item.query)"
      >
        <span class="suggestion-icon"
          ><AppIcon :name="item.icon" :size="21" /></span
        ><strong>{{ item.title }}</strong
        ><span>{{ item.subtitle }}</span
        ><AppIcon name="right" :size="15" class="suggestion-arrow" />
      </button>
    </div>
    <div v-if="!hasConversation" class="welcome-start">
      <button class="primary-button" @click="$emit('start', 'ollama')">
        Bắt đầu với model local<AppIcon name="right" :size="16" /></button
      ><button class="text-button" @click="$emit('start', 'demo')">
        Thử luồng mẫu trước
      </button>
    </div>
    <p class="welcome-note">
      <AppIcon name="shield" :size="13" />Dữ liệu cửa hàng giả lập, dành cho
      thực hành xây ứng dụng AI.
    </p>
  </div>
</template>
