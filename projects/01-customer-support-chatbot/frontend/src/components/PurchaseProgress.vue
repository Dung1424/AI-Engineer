<script setup lang="ts">
import { RouterLink } from "vue-router";
import AppIcon from "./AppIcon.vue";
defineProps<{ step: "cart" | "checkout" }>();
</script>
<template>
  <nav class="purchase-progress" aria-label="Các bước đặt hàng">
    <RouterLink
      to="/cart"
      :aria-current="step === 'cart' ? 'step' : undefined"
      :class="{ complete: step === 'checkout' }"
      ><span
        ><AppIcon v-if="step === 'checkout'" name="check" :size="14" /><template
          v-else
          >1</template
        ></span
      >Giỏ hàng</RouterLink
    >
    <span class="progress-line" aria-hidden="true"></span>
    <span :aria-current="step === 'checkout' ? 'step' : undefined"
      ><span>2</span>Xác nhận</span
    >
    <span class="progress-line" aria-hidden="true"></span>
    <span><span>3</span>Hoàn tất</span>
  </nav>
</template>
