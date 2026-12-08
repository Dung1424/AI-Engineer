<script setup lang="ts">
import AppIcon from "./AppIcon.vue";
defineProps<{ busy: boolean; loading: boolean }>();
const emit = defineEmits<{ sample: [string]; upload: [] }>();
</script>
<template>
  <section class="empty-workspace">
    <div class="empty-hero">
      <div class="document-illustration">
        <span class="illustration-sheet sheet-back"></span>
        <div class="illustration-sheet sheet-front">
          <AppIcon name="file" :size="34" /><i></i><i></i><i></i>
        </div>
        <span class="illustration-check"
          ><AppIcon name="check" :size="22" /></span
        ><span class="illustration-spark"
          ><AppIcon name="spark" :size="20"
        /></span>
      </div>
      <span class="eyebrow">BẮT ĐẦU TỪ MỘT TÀI LIỆU</span>
      <h2>Ít nhập tay hơn.<br />Nhiều điều rõ ràng hơn.</h2>
      <p>
        Thêm hóa đơn hoặc hợp đồng. Mây giúp đọc các trường<br
          class="desktop-break"
        />
        thông tin để bạn kiểm tra, chỉnh sửa và xác nhận.
      </p>
      <button
        class="primary-button"
        :disabled="busy || loading"
        @click="emit('upload')"
      >
        <AppIcon name="plus" :size="17" />Thêm tài liệu đầu tiên<AppIcon
          name="right"
          :size="15"
        />
      </button>
      <div class="flow-steps">
        <span><b>1</b>Đọc tài liệu</span><i></i
        ><span><b>2</b>Đối chiếu nguồn</span><i></i
        ><span><b>3</b>Xuất dữ liệu</span>
      </div>
    </div>
    <div class="sample-section">
      <div class="sample-heading">
        <h3>Thử trước với tài liệu mẫu</h3>
        <span>DỮ LIỆU GIẢ LẬP · KHÔNG CẦN MODEL</span>
      </div>
      <div class="sample-cards">
        <button :disabled="busy || loading" @click="emit('sample', 'invoice')">
          <span class="sample-icon violet"
            ><AppIcon name="file" :size="22" /></span
          ><strong>Một hóa đơn rõ ràng</strong>
          <p>Đọc số hóa đơn, ngày lập và các khoản tiền.</p>
          <span class="sample-open"
            >Mở mẫu hóa đơn<AppIcon name="right" :size="14"
          /></span></button
        ><button
          :disabled="busy || loading"
          @click="emit('sample', 'invoice-error')"
        >
          <span class="sample-icon amber"
            ><AppIcon name="search" :size="22" /></span
          ><strong>Tìm một sai lệch</strong>
          <p>Tự đối chiếu hóa đơn có tổng tiền chưa khớp.</p>
          <span class="sample-open"
            >Thử phát hiện sai lệch<AppIcon name="right" :size="14"
          /></span></button
        ><button
          :disabled="busy || loading"
          @click="emit('sample', 'contract')"
        >
          <span class="sample-icon green"
            ><AppIcon name="book" :size="22" /></span
          ><strong>Hiểu một hợp đồng</strong>
          <p>Đọc các bên, thời hạn và giá trị hợp đồng.</p>
          <span class="sample-open"
            >Mở mẫu hợp đồng<AppIcon name="right" :size="14"
          /></span>
        </button>
      </div>
    </div>
  </section>
</template>
