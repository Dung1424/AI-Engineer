<script setup lang="ts">
import App from "./App.vue";
</script>
<template>
  <Suspense
    ><App /><template #fallback
      ><div class="boot-screen">
        <div class="loading-orbit"></div>
        <p>Đang mở không gian học của bạn…</p>
      </div></template
    ></Suspense
  >
</template>
