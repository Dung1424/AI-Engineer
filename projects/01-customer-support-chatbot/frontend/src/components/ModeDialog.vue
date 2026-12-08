<script setup lang="ts">
import { nextTick, ref, watch } from "vue";
import type { Provider, SystemInfo } from "../types";
import AppIcon from "./AppIcon.vue";
const props = defineProps<{
  open: boolean;
  busy: boolean;
  system: SystemInfo | null;
  initial: Provider;
}>();
const emit = defineEmits<{ close: []; create: [provider: Provider] }>();
const dialog = ref<HTMLDialogElement>();
const provider = ref<Provider>("ollama");
watch(
  () => props.open,
  async (value) => {
    if (value) {
      provider.value = props.initial;
      await nextTick();
      dialog.value?.showModal();
    } else dialog.value?.close();
  },
);
</script>
<template>
  <dialog ref="dialog" class="mode-dialog" @cancel.prevent="emit('close')">
    <button
      class="icon-button dialog-close"
      aria-label="Đóng"
      :disabled="busy"
      @click="emit('close')"
    >
      <AppIcon name="close" />
    </button>
    <span class="eyebrow">BẮT ĐẦU HỘI THOẠI</span>
    <h2>Bạn muốn sử dụng chế độ nào?</h2>
    <p>Mỗi cuộc trò chuyện giữ một chế độ để kết quả luôn rõ nguồn.</p>
    <label class="mode-option" :class="{ chosen: provider === 'ollama' }"
      ><input v-model="provider" type="radio" value="ollama" />
      <div>
        <strong>Model local qua Ollama</strong
        ><span>Dùng model thật để hiểu yêu cầu và chọn công cụ.</span
        ><small v-if="system?.ollama.state !== 'available'"
          >Cần cấu hình Ollama trước khi gửi tin nhắn.</small
        >
      </div>
      <AppIcon name="spark"
    /></label>
    <label class="mode-option" :class="{ chosen: provider === 'demo' }"
      ><input v-model="provider" type="radio" value="demo" />
      <div>
        <strong>Thử luồng mẫu</strong
        ><span>Kịch bản cố định để thử giao diện, lưu trữ và tool.</span
        ><small>Không gọi LLM. Dùng dữ liệu cửa hàng giả lập.</small>
      </div>
      <AppIcon name="chat"
    /></label>
    <button
      class="primary-button full"
      :disabled="busy"
      @click="emit('create', provider)"
    >
      {{ busy ? "Đang tạo…" : "Tạo cuộc trò chuyện"
      }}<AppIcon name="right" :size="17" />
    </button>
  </dialog>
</template>
