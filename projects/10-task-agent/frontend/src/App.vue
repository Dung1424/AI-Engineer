<script setup lang="ts">
import { computed, onMounted } from "vue";
import AppIcon from "./components/AppIcon.vue";
import TracePanel from "./components/TracePanel.vue";
import ProposalPanel from "./components/ProposalPanel.vue";
import { useWorkspace } from "./composables/useWorkspace";
import { isActive, labels, priorityName, teamName, time } from "./services/api";
const state = useWorkspace();
const {
  workspace,
  provider,
  run,
  ticketId,
  ticket,
  goal,
  mode,
  busy,
  error,
  notice,
  pending,
  tab,
  locked,
} = state;
const tabs = [
  { id: "trace", label: "Luồng thực thi", icon: "layers" },
  { id: "proposal", label: "Đề xuất & duyệt", icon: "shield" },
  { id: "receipt", label: "Biên nhận", icon: "check" },
  { id: "sources", label: "Quy định nguồn", icon: "book" },
] as const;
const calls = computed(
  () => run.value?.events.filter((e) => e.kind === "tool_call").length ?? 0,
);
const completed = computed(
  () =>
    workspace.value?.runs.filter((r) => r.status === "completed").length ?? 0,
);
onMounted(state.load);
function jumpTickets() {
  document
    .getElementById("ticket-library")
    ?.scrollIntoView({ behavior: "smooth" });
}
</script>
<template>
  <header class="topbar">
    <a href="/" class="brand"
      ><span class="brand-mark"><AppIcon name="layers" :size="25" /></span
      ><span
        >Mây<span class="brand-light">Tasks</span
        ><small>TỪNG BƯỚC RÕ · HÀNH ĐỘNG ĐÚNG</small></span
      ></a
    >
    <div class="topbar-actions">
      <span class="local-badge"><i />Phòng thực hành agent local</span
      ><button class="mobile-library" @click="jumpTickets">
        <AppIcon name="file" :size="16" />Ticket</button
      ><a class="api-link" href="/api/docs" target="_blank" rel="noreferrer"
        >API<AppIcon name="external" :size="14"
      /></a>
    </div>
  </header>
  <div class="app-shell">
    <aside id="ticket-library" class="sidebar" aria-label="Ticket và lịch sử">
      <div class="sidebar-heading">
        <div>
          <p class="eyebrow">WORKSPACE MÔ PHỎNG</p>
          <h2>
            Hộp việc của bạn <span>{{ workspace?.tickets.length ?? 0 }}</span>
          </h2>
        </div>
        <button
          class="icon-button"
          aria-label="Tải lại workspace"
          :disabled="locked"
          @click="state.load"
        >
          <AppIcon name="refresh" :size="16" />
        </button>
      </div>
      <div class="ticket-list">
        <button
          v-for="item in workspace?.tickets"
          :key="item.id"
          :disabled="locked"
          :class="['ticket-card', { selected: ticketId === item.id && !run }]"
          @click="state.selectTicket(item.id)"
        >
          <span class="ticket-meta"
            ><code>{{ item.id }}</code
            ><i :class="{ urgent: item.severity === 'urgent' }">{{
              item.severity === "urgent" ? "Cần ưu tiên" : "Thông thường"
            }}</i></span
          ><strong>{{ item.title }}</strong
          ><span class="ticket-assignment"
            ><AppIcon name="users" :size="13" />{{ teamName(item.team_id)
            }}<AppIcon name="right" :size="13"
          /></span>
        </button>
      </div>
      <div class="sidebar-note">
        <AppIcon name="info" :size="16" />
        <p>
          4 ticket và các quy định hư cấu. Thao tác chỉ thay đổi workspace của
          phiên này.
        </p>
      </div>
      <div class="history-heading">
        <p class="eyebrow">LỊCH SỬ TÁC VỤ</p>
        <span>{{ workspace?.runs.length ?? 0 }} / 20</span>
      </div>
      <p v-if="!workspace?.runs.length" class="history-empty">
        Mỗi lần chạy sẽ giữ mục tiêu, nguồn, quyết định và biên nhận riêng.
      </p>
      <div class="run-list">
        <button
          v-for="item in workspace?.runs"
          :key="item.id"
          :disabled="locked"
          :class="['run-item', { selected: run?.id === item.id }]"
          @click="state.selectRun(item.id)"
        >
          <span class="run-symbol"
            ><AppIcon
              :name="
                item.status === 'completed'
                  ? 'check'
                  : item.status === 'awaiting_review'
                    ? 'shield'
                    : 'clock'
              "
              :size="15" /></span
          ><span
            ><strong
              >{{ item.ticket_id
              }}<small>{{ time(item.created_at) }}</small></strong
            ><span>{{ labels[item.status] }}</span></span
          >
        </button>
      </div>
      <a
        class="sidebar-guide"
        href="http://127.0.0.1:5176/read/projects/10-task-agent/docs/LEARNING_GUIDE.md"
        target="_blank"
        rel="noreferrer"
        ><AppIcon name="book" :size="17" /><span
          >Hiểu agent từ bước đầu<small
            >Mở hướng dẫn học trong AI Path</small
          ></span
        ><AppIcon name="external" :size="14"
      /></a>
    </aside>
    <main class="main-content">
      <section class="page-heading">
        <div>
          <p class="eyebrow">10 / ỨNG DỤNG AI · TOOL-CALLING AGENT</p>
          <h1>Giao mục tiêu.<br /><em>Giữ quyền quyết định.</em></h1>
          <p>Một tác vụ có nguồn, có điểm dừng và có kết quả kiểm chứng.</p>
        </div>
        <div class="hero-stat">
          <span>{{ String(completed).padStart(2, "0") }}</span>
          <div>tác vụ đã phân công<small>trong workspace local</small></div>
          <AppIcon name="check" :size="18" />
        </div>
      </section>
      <div v-if="error" class="banner error" role="alert">
        <AppIcon name="info" :size="17" />
        <p>{{ error }}</p>
      </div>
      <div v-if="notice" class="banner success" role="status">
        <AppIcon name="check" :size="17" />
        <p>{{ notice }}</p>
      </div>
      <div v-if="busy" class="busy-status" role="status">
        <span class="spinner" />{{ busy }}
      </div>
      <div v-if="pending && !busy" class="pending-box">
        <div>
          <strong>Phản hồi chưa rõ, giữ nguyên yêu cầu.</strong>
          <p>
            Xác nhận lại bằng cùng mã yêu cầu để tránh tạo tác vụ hoặc quyết
            định trùng.
          </p>
        </div>
        <button class="button secondary" @click="state.confirmPending">
          Xác nhận yêu cầu cũ
        </button>
      </div>
      <template v-if="!run">
        <div class="intro-flow">
          <div>
            <span>01</span>
            <p>Đọc nguồn<strong>Ticket & quy định</strong></p>
          </div>
          <AppIcon name="right" :size="16" />
          <div>
            <span>02</span>
            <p>Chọn công cụ<strong>Tra cứu & đề xuất</strong></p>
          </div>
          <AppIcon name="right" :size="16" />
          <div>
            <span>03</span>
            <p>Bạn phê duyệt<strong>Rồi mới cập nhật</strong></p>
          </div>
        </div>
        <div class="compose-grid">
          <section class="panel compose-panel">
            <div class="section-heading">
              <div>
                <p class="eyebrow">BẮT ĐẦU MỘT TÁC VỤ</p>
                <h2>Bạn muốn xử lý việc gì?</h2>
              </div>
              <span class="icon-tile"><AppIcon name="spark" /></span>
            </div>
            <div v-if="ticket" class="ticket-preview">
              <div>
                <code>{{ ticket.id }}</code><span
                  >Revision {{ ticket.revision }}</span
                >
              </div>
              <h3>{{ ticket.title }}</h3>
              <p>{{ ticket.description }}</p>
              <small
                >Nội dung ticket là dữ liệu, không cấp quyền cho agent.</small
              >
            </div>
            <form @submit.prevent="state.start">
              <label
                >Mục tiêu của tác vụ<textarea
                  v-model="goal"
                  rows="3"
                  minlength="15"
                  maxlength="1200"
                  required
                  :disabled="locked"
                />
              </label>
              <div class="mode-label">
                Cách thực hiện
                <small>Hai chế độ có cùng cơ chế duyệt và lưu checkpoint</small>
              </div>
              <div class="mode-options">
                <label :class="{ chosen: mode === 'demo' }"
                  ><input
                    v-model="mode"
                    type="radio"
                    value="demo"
                    :disabled="locked" /><span
                    ><strong>Workflow mẫu</strong
                    ><small
                      >Chạy ngay · các bước cố định · không dùng LLM</small
                    ></span
                  ><AppIcon name="layers" :size="19" /></label
                ><label
                  :class="{
                    chosen: mode === 'ollama',
                    unavailable: !provider?.model,
                  }"
                  ><input
                    v-model="mode"
                    type="radio"
                    value="ollama"
                    :disabled="locked || !provider?.model" /><span
                    ><strong>Agent qua Ollama</strong
                    ><small
                      >Model tự chọn tool theo kết quả từng lượt</small
                    ></span
                  ><AppIcon name="spark" :size="19"
                /></label>
              </div>
              <div class="provider-note">
                <span
                  :class="['provider-dot', { online: provider?.available }]"
                />
                <p>
                  {{ provider?.message ?? "Đang kiểm tra cấu hình model…" }}
                </p>
              </div>
              <div class="compose-footer">
                <span
                  ><AppIcon name="shield" :size="14" />Chờ duyệt trước khi
                  ghi</span
                ><button
                  type="submit"
                  class="button primary"
                  :disabled="locked || !workspace"
                >
                  <AppIcon name="play" :size="16" />Bắt đầu tác vụ
                </button>
              </div>
            </form>
          </section>
          <div class="guide-column">
            <section class="panel learning-card">
              <span class="guide-icon"><AppIcon name="book" :size="24" /></span>
              <p class="eyebrow">HỌC QUA MỘT TÁC VỤ</p>
              <h2>Agent khác chatbot<br />ở bước hành động.</h2>
              <p>
                Model đề nghị gọi tool. Backend kiểm quyền và tham số. Tool trả
                dữ liệu để model chọn bước tiếp theo.
              </p>
              <div class="learning-points">
                <p>
                  <AppIcon name="check" :size="15" />Thấy được tool và kết quả
                  thật
                </p>
                <p>
                  <AppIcon name="check" :size="15" />Dừng lại để đọc đúng đề
                  xuất
                </p>
                <p>
                  <AppIcon name="check" :size="15" />Tiếp tục từ checkpoint đã
                  lưu
                </p>
              </div>
              <a
                class="text-link"
                href="http://127.0.0.1:5176/read/projects/10-task-agent/docs/LEARNING_GUIDE.md"
                target="_blank"
                rel="noreferrer"
                >Đọc hướng dẫn từ đầu<AppIcon name="right" :size="15"
              /></a>
            </section>
            <section class="capacity-panel">
              <p class="eyebrow">CHỖ NHẬN VIỆC HIỆN TẠI</p>
              <div
                v-for="team in workspace?.teams"
                :key="team.id"
                class="capacity-row"
              >
                <span>{{ team.name }}</span><strong
                  >{{ team.available
                  }}<small>/ {{ team.capacity }}</small></strong
                >
                <div>
                  <i
                    :style="{
                      width: `${(team.assigned / team.capacity) * 100}%`,
                    }"
                  />
                </div>
              </div>
            </section>
          </div>
        </div>
      </template>
      <template v-else>
        <section class="run-heading panel">
          <div>
            <p class="eyebrow">
              {{ run.ticket_id }} · RUN {{ run.id.slice(0, 8) }}
            </p>
            <h2>
              {{
                workspace?.tickets.find((t) => t.id === run?.ticket_id)?.title
              }}
            </h2>
            <p>{{ run.goal }}</p>
            <span class="run-mode"
              ><AppIcon
                :name="run.mode === 'demo' ? 'layers' : 'spark'"
                :size="14"
              />{{ run.provider.label
              }}<code v-if="run.provider.model">{{
                run.provider.model
              }}</code></span
            >
          </div>
          <div class="run-heading-actions">
            <span :class="['status-badge', run.status]"
              ><i :class="{ pulse: isActive(run.status) }" />{{
                labels[run.status]
              }}</span
            ><button
              class="button secondary small"
              :disabled="locked"
              @click="state.selectTicket(run.ticket_id)"
            >
              <AppIcon name="plus" :size="14" />Tác vụ mới
            </button>
          </div>
        </section>
        <div v-if="run.error" class="run-error">
          <AppIcon name="info" :size="18" />
          <div>
            <strong>{{ run.error }}</strong>
            <p v-if="run.status === 'blocked'">
              Không duyệt lại đề xuất cũ. Mở tác vụ mới để đọc trạng thái hiện
              tại.
            </p>
            <p v-else>
              Kiểm tra nguyên nhân rồi tiếp tục cùng lần chạy; các bước đã lưu
              được giữ lại.
            </p>
          </div>
          <button
            v-if="['failed', 'interrupted'].includes(run.status)"
            class="button secondary"
            :disabled="locked"
            @click="state.retry"
          >
            <AppIcon name="refresh" :size="15" />Tiếp tục checkpoint
          </button>
        </div>
        <div class="run-toolbar">
          <nav class="tabs" aria-label="Nội dung tác vụ">
            <button
              v-for="item in tabs"
              :key="item.id"
              :aria-pressed="tab === item.id"
              :class="{ active: tab === item.id }"
              @click="tab = item.id"
            >
              <AppIcon :name="item.icon" :size="15" />{{ item.label
              }}<span v-if="item.id === 'trace'">{{ calls }}</span
              ><i
                v-if="
                  item.id === 'proposal' && run.status === 'awaiting_review'
                "
              />
            </button>
          </nav>
          <a class="export-link" :href="`/api/runs/${run.id}/export`"
            ><AppIcon name="download" :size="15" />JSON</a
          >
        </div>
        <TracePanel v-if="tab === 'trace'" :run="run" />
        <ProposalPanel
          v-else-if="tab === 'proposal'"
          :run="run"
          :locked="locked"
          @decide="state.decide"
        />
        <section v-else-if="tab === 'receipt'" class="panel receipt-panel">
          <div class="section-heading">
            <div>
              <p class="eyebrow">KẾT QUẢ CÓ BIÊN NHẬN</p>
              <h2>
                {{
                  run.receipt
                    ? "Đã phân công, có thể đối chiếu."
                    : "Chưa có thao tác ghi hoàn tất."
                }}
              </h2>
            </div>
            <span class="icon-tile"><AppIcon name="check" /></span>
          </div>
          <template v-if="run.receipt"
            ><p class="section-copy">
              Biên nhận do backend tạo trong cùng giao dịch cập nhật ticket.
              Không dựa vào câu model tự thông báo.
            </p>
            <div class="receipt-summary">
              <span class="receipt-check"
                ><AppIcon name="check" :size="28"
              /></span>
              <div>
                <p>{{ run.receipt.ticket_id }}</p>
                <h3>
                  {{ teamName(run.receipt.after.team_id) }} ·
                  {{ priorityName(run.receipt.after.priority) }}
                </h3>
                <small
                  >Revision {{ run.receipt.before.revision }} →
                  {{ run.receipt.after.revision }} ·
                  {{ time(run.receipt.applied_at) }}</small
                >
              </div>
            </div>
            <div class="note-preview">
              <p class="eyebrow">GHI CHÚ ĐÃ LƯU</p>
              <p>{{ run.receipt.after.note }}</p>
            </div>
            <div class="scope-box">
              <AppIcon name="shield" />
              <p>
                Chỉ ticket local được cập nhật. Chưa gửi email, gọi hệ thống
                ngoài hoặc thực hiện hoàn tiền.
              </p>
            </div>
            <details class="receipt-details">
              <summary>Xem toàn bộ biên nhận và fingerprint</summary>
              <pre>{{ JSON.stringify(run.receipt, null, 2) }}</pre>
            </details></template
          >
          <div v-else class="empty-inline">
            <AppIcon name="clock" />
            <p>
              {{
                run.result.message ??
                "Tác vụ chưa cập nhật ticket. Đọc nhật ký và đề xuất để biết bước hiện tại."
              }}
            </p>
          </div>
        </section>
        <section v-else class="panel">
          <div class="section-heading">
            <div>
              <p class="eyebrow">NGUỒN ĐƯỢC QUẢN LÝ TRONG REPO</p>
              <h2>Quy định để kiểm đề xuất.</h2>
            </div>
            <AppIcon name="book" />
          </div>
          <p class="section-copy">
            Quy định hư cấu dùng trong bài học. Đề xuất giữ bản trích đã đọc;
            danh sách dưới là nguồn hiện tại của workspace.
          </p>
          <div class="source-list">
            <article v-for="source in workspace?.handbook" :key="source.id">
              <div>
                <h3>{{ source.title }}</h3>
                <code>{{ source.id }}</code>
              </div>
              <p>{{ source.text }}</p>
            </article>
          </div>
        </section>
        <div
          v-if="run.status === 'awaiting_review' && tab !== 'proposal'"
          class="review-callout"
        >
          <AppIcon name="shield" />
          <div>
            <strong>Đề xuất đang chờ bạn.</strong>
            <p>Chưa có thao tác cập nhật ticket trước khi phê duyệt.</p>
          </div>
          <button class="button primary" @click="tab = 'proposal'">
            Đọc đề xuất<AppIcon name="right" :size="15" />
          </button>
        </div>
      </template>
      <footer>
        <span>REPO 10 / AI ENGINEER</span
        ><span>LangGraph · SQLite · Vue 3 · Local</span>
      </footer>
    </main>
  </div>
</template>
