<script setup lang="ts">
import type { RunDetail } from "../types";
import { priorityName, teamName } from "../services/api";
import AppIcon from "./AppIcon.vue";
defineProps<{ run: RunDetail; locked: boolean }>();
defineEmits<{ decide: [decision: "approve" | "reject"] }>();
</script>
<template>
  <section class="panel proposal-panel">
    <div class="section-heading">
      <div>
        <p class="eyebrow">ĐỀ XUẤT TRƯỚC KHI THỰC HIỆN</p>
        <h2>Bạn là người quyết định.</h2>
      </div>
      <span class="icon-tile"><AppIcon name="shield" /></span>
    </div>
    <template v-if="run.proposal.ticket_id">
      <p class="section-copy">
        Đọc nội dung thay đổi và quy định đã dùng. Phê duyệt gắn đúng đề xuất
        này; ticket thay đổi sau đó sẽ khiến thao tác bị chặn.
      </p>
      <div class="change-grid">
        <div>
          <span>Ticket được cập nhật</span
          ><strong>{{ run.proposal.ticket_id }}</strong
          ><small>Revision nguồn {{ run.proposal.ticket_revision }}</small>
        </div>
        <div>
          <span>Nhóm nhận việc</span
          ><small>{{
            teamName(run.proposal.ticket_snapshot?.team_id ?? "")
          }}</small
          ><strong>{{ teamName(run.proposal.team_id ?? "") }}</strong>
        </div>
        <div>
          <span>Mức ưu tiên</span
          ><small>{{
            priorityName(run.proposal.ticket_snapshot?.priority ?? "")
          }}</small
          ><strong>{{ priorityName(run.proposal.priority ?? "") }}</strong>
        </div>
      </div>
      <div class="review-text">
        <h3>Căn cứ đề xuất</h3>
        <p>{{ run.proposal.rationale }}</p>
      </div>
      <div class="note-preview">
        <p class="eyebrow">GHI CHÚ NỘI BỘ SẼ ĐƯỢC LƯU</p>
        <p>{{ run.proposal.draft_note }}</p>
      </div>
      <h3 class="sources-heading">Quy định đã được đọc</h3>
      <div class="source-list">
        <article v-for="source in run.proposal.sources" :key="source.id">
          <div>
            <AppIcon name="book" :size="16" />
            <h3>{{ source.title }}</h3>
            <code>{{ source.id }}</code>
          </div>
          <p>{{ source.text }}</p>
        </article>
      </div>
      <div class="scope-box">
        <AppIcon name="info" />
        <p>{{ run.proposal.scope }}</p>
      </div>
      <div class="proposal-footer">
        <div>
          <span>SHA-256 đề xuất</span
          ><code>{{ run.proposal_hash.slice(0, 20) }}…</code>
        </div>
        <div v-if="run.status === 'awaiting_review'" class="button-row">
          <button
            class="button secondary"
            :disabled="locked"
            @click="$emit('decide', 'reject')"
          >
            <AppIcon name="close" :size="15" />Từ chối</button
          ><button
            class="button primary"
            :disabled="locked"
            @click="$emit('decide', 'approve')"
          >
            <AppIcon name="check" :size="16" />Phê duyệt và phân công
          </button>
        </div>
        <span v-else class="muted">Đề xuất này không còn mở để duyệt.</span>
      </div>
    </template>
    <div v-else class="empty-inline">
      <AppIcon name="layers" />
      <p>Chưa có đề xuất. Xem nhật ký để biết agent đã đọc được những gì.</p>
    </div>
  </section>
</template>
