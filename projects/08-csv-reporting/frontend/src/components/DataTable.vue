<script setup lang="ts">
import type { Column, Row } from "../types";
defineProps<{
  columns: Column[];
  rows: Row[];
  total: number;
  page: number;
  disabled: boolean;
}>();
defineEmits<{ page: [page: number] }>();
</script>
<template>
  <div class="table-scroll" tabindex="0" aria-label="Bảng dữ liệu nguồn">
    <table>
      <thead>
        <tr>
          <th scope="col">Bản ghi / dòng</th>
          <th v-for="c in columns" :key="c.name" scope="col">{{ c.name }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.record">
          <th scope="row">
            <b>#{{ row.record }}</b
            ><small>Dòng {{ row.line }}</small>
          </th>
          <td v-for="(cell, index) in row.cells" :key="index" :title="cell">
            <span v-if="cell.trim()">{{ cell }}</span><span
              v-else
              class="missing-cell"
              >Ô trống</span
            >
          </td>
        </tr>
        <tr v-if="!rows.length">
          <td :colspan="columns.length + 1" class="muted">
            Không có dòng trong phạm vi này.
          </td>
        </tr>
      </tbody>
    </table>
  </div>
  <div class="pagination">
    <span
      >{{ total }} dòng ·
      {{
        rows.length
          ? `${(page - 1) * 50 + 1}–${(page - 1) * 50 + rows.length}`
          : "0"
      }}
      đang hiển thị</span
    >
    <div>
      <button
        class="button compact"
        :disabled="disabled || page <= 1"
        @click="$emit('page', page - 1)"
      >
        Trước</button
      ><b>{{ page }} / {{ Math.max(1, Math.ceil(total / 50)) }}</b
      ><button
        class="button compact"
        :disabled="disabled || page * 50 >= total"
        @click="$emit('page', page + 1)"
      >
        Sau
      </button>
    </div>
  </div>
</template>
