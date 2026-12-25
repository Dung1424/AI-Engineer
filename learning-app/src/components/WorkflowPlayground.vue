<script setup lang="ts">
import { computed, ref, watch } from "vue";

export type WorkflowLabMode =
  | "tool-contract"
  | "state-machine"
  | "retry-backoff"
  | "idempotency-lock"
  | "bounded-agent"
  | "trace-reconcile";

const props = defineProps<{
  path: string;
}>();

const LAB_OPTIONS: { id: WorkflowLabMode; label: string }[] = [
  { id: "tool-contract", label: "Tool & Allowlist" },
  { id: "state-machine", label: "State & Review" },
  { id: "retry-backoff", label: "Retry & Timeout" },
  { id: "idempotency-lock", label: "Idempotency & Lock" },
  { id: "bounded-agent", label: "Agent Budget Loop" },
  { id: "trace-reconcile", label: "Trace & Đối chiếu" },
];

function inferMode(path: string): WorkflowLabMode | null {
  if (!path.startsWith("06-tools-and-workflows/")) return null;
  if (path === "06-tools-and-workflows/README.md") return "state-machine";
  if (
    path.includes("01-tools-and-workflows/") ||
    path.includes("02-contracts-and-permissions/")
  ) {
    return "tool-contract";
  }
  if (path.includes("03-workflow-and-state/")) return "state-machine";
  if (path.includes("04-errors-and-recovery/")) return "retry-backoff";
  if (path.includes("05-idempotency-and-transactions/")) return "idempotency-lock";
  if (path.includes("06-bounded-agents/")) return "bounded-agent";
  if (
    path.includes("07-tracing-and-evaluation/") ||
    path.includes("08-report-project-and-api/")
  ) {
    return "trace-reconcile";
  }
  return null;
}

const inferred = computed(() => inferMode(props.path));
const activeMode = ref<WorkflowLabMode>(inferred.value ?? "tool-contract");

watch(
  () => props.path,
  () => {
    const next = inferMode(props.path);
    if (next) activeMode.value = next;
  },
);

/* ===== 1. Tool Proposal, Schema & Step Allowlist ===== */
type ProposalKey = "valid_agg" | "path_inject" | "publish_deny" | "bad_schema";
const proposalKey = ref<ProposalKey>("valid_agg");

const PROPOSALS: Record<
  ProposalKey,
  { label: string; tool: string; args: string; allowed: boolean; status: string; reason: string }
> = {
  valid_agg: {
    label: "aggregate_sales (hợp lệ)",
    tool: "aggregate_sales",
    args: '{"currency": "USD"} (snapshot do SERVER cấp)',
    allowed: true,
    status: "CHO PHÉP THỰC THI",
    reason: "Nằm trong allowlist bước hiện tại, schema hợp lệ, dùng trusted snapshot của server → trả tổng 91.45 USD.",
  },
  path_inject: {
    label: "Truyền path ngoài /etc/passwd",
    tool: "aggregate_sales",
    args: '{"file_path": "/etc/passwd"}',
    allowed: false,
    status: "CHẶN (Schema / Trusted Context)",
    reason: "Model KHÔNG được chọn đường dẫn file tùy ý; snapshot đầu vào phải do server cấp qua trusted context.",
  },
  publish_deny: {
    label: "Model đòi publish_report",
    tool: "publish_report",
    args: '{"run_id": "run-01"}',
    allowed: false,
    status: "CHẶN (Allowlist)",
    reason: "Dù publish_report có trong registry, bước Agent KHÔNG có quyền publish — phải qua duyệt bản nháp (review)!",
  },
  bad_schema: {
    label: "JSON đúng nhưng sai miền giá trị",
    tool: "aggregate_sales",
    args: '{"min_amount": -500}',
    allowed: false,
    status: "CHẶN (422 Validation)",
    reason: "JSON đúng cú pháp chưa đủ để gọi handler: min_amount âm bị Pydantic chặn trước khi chạm logic.",
  },
};

/* ===== 2. Workflow State Machine & Draft Hash Review ===== */
type RunState = "created" | "validated" | "drafted" | "awaiting_review" | "completed" | "rejected";
const runState = ref<RunState>("created");
const draftHash = ref("sha256:9f4a21");
const reviewHashMatches = ref(true);
const stateMsg = ref("Bắt đầu từ snapshot CSV đã khóa. Bấm các bước để chuyển trạng thái hợp lệ.");

function advanceState() {
  if (runState.value === "created") {
    runState.value = "validated";
    stateMsg.value = "Đã kiểm dữ liệu & tính tổng chính xác bằng Python Decimal = 91.45 USD.";
  } else if (runState.value === "validated") {
    runState.value = "drafted";
    stateMsg.value = `Đã tạo bản nháp gắn hash ${draftHash.value}.`;
  } else if (runState.value === "drafted") {
    runState.value = "awaiting_review";
    stateMsg.value = "Đang chờ người duyệt (Human-in-the-loop) kiểm tra đúng hash bản nháp.";
  } else if (runState.value === "awaiting_review") {
    stateMsg.value = "CHẶN: Không thể advance thẳng để bỏ qua review! Phải gọi endpoint approve/reject kèm hash.";
  }
}

function submitReview(approve: boolean) {
  if (runState.value !== "awaiting_review") {
    stateMsg.value = "Chỉ duyệt được khi run đang ở trạng thái awaiting_review.";
    return;
  }
  if (!reviewHashMatches.value) {
    stateMsg.value = "409 CONFLICT: Hash bản nháp đã đổi so với bản người duyệt vừa xem — từ chối công bố!";
    return;
  }
  runState.value = approve ? "completed" : "rejected";
  stateMsg.value = approve
    ? "Đã ghi publication + trạng thái completed trong CÙNG 1 transaction SQLite!"
    : "Bản nháp đã bị từ chối (terminal state: rejected).";
}

function resetStateMachine() {
  runState.value = "created";
  reviewHashMatches.value = true;
  stateMsg.value = "Đã đặt lại trạng thái created.";
}

/* ===== 3. Retry Policy & Backoff ===== */
const failureType = ref<"transient_503" | "dup_order_id">("transient_503");
const effectKind = ref<"read_only" | "send_email">("read_only");
const maxAttempts = ref(2);

const retryPlan = computed(() => {
  if (failureType.value === "dup_order_id") {
    return {
      shouldRetry: false,
      verdict: "KHÔNG RETRY → FAILED NGAY",
      detail: "Lỗi dữ liệu (trùng order_id) có thử lại 100 lần vẫn sai y nguyên; phải dừng báo lỗi để sửa dữ liệu nguồn.",
      delays: [] as number[],
    };
  }
  if (effectKind.value === "send_email") {
    return {
      shouldRetry: false,
      verdict: "CẢNH BÁO: KHÔNG DÙNG READ-ONLY RETRY!",
      detail: "Gửi email có tác dụng ngoài không hoàn tác được; retry khi timeout có nguy cơ gửi trùng nhiều email nếu thiếu idempotency key từ phía nhận.",
      delays: [] as number[],
    };
  }
  const delays = Array.from({ length: Math.max(0, maxAttempts.value - 1) }, (_, i) => 0.5 * 2 ** i);
  return {
    shouldRetry: true,
    verdict: `CHO PHÉP TỐI ĐA ${maxAttempts.value} LẦN GỌI HANDLER`,
    detail: `1 lần chạy đầu + ${maxAttempts.value - 1} lần retry có backoff (${delays.join("s, ") || "0"}s). Hết budget → chuyển trạng thái blocked để xử lý rồi resume.`,
    delays,
  };
});

/* ===== 4. Idempotency Key & Optimistic Lock ===== */
const idemScenario = ref<"same_payload" | "diff_payload" | "concurrent_v0">("same_payload");

const idemOutcome = computed(() => {
  if (idemScenario.value === "same_payload") {
    return {
      req1: "200 OK — Tạo run-101 với key='req-abc' (version=0)",
      req2: "200 OK (REPLAY) — Trùng key & cùng payload → trả lại đúng run-101, KHÔNG tạo trùng!",
      safe: true,
    };
  }
  if (idemScenario.value === "diff_payload") {
    return {
      req1: "200 OK — Lưu key='req-abc' với payload snapshot_A",
      req2: "409 CONFLICT — Trùng key='req-abc' nhưng payload đổi thành snapshot_B → CHẶN, không ghi đè im lặng!",
      safe: false,
    };
  }
  return {
    req1: "Request A (expected_version=0) → THẮNG: nâng version 0 → 1",
    req2: "Request B (expected_version=0) → 409 STALE VERSION: không được bỏ qua để ép advance!",
    safe: false,
  };
});

/* ===== 5. Bounded Agent Budget Loop ===== */
const maxTurns = ref(3);
const maxToolCalls = ref(4);
const usedTurns = ref(0);
const usedTools = ref(0);
const factsVerified = ref(false);

const agentStatus = computed(() => {
  if (factsVerified.value) return "HOÀN THÀNH NHÁP (đã xác minh đủ facts, vẫn CHƯA tự publish)";
  if (usedTurns.value >= maxTurns.value || usedTools.value >= maxToolCalls.value) {
    return "DỪNG VÌ HẾT BUDGET (chưa xác minh xong nghiệp vụ!)";
  }
  return "ĐANG CHẠY TRONG NGÂN SÁCH";
});

function runAgentTurn(toolsInTurn: number, verifyNow: boolean) {
  if (usedTurns.value >= maxTurns.value || usedTools.value >= maxToolCalls.value || factsVerified.value) return;
  usedTurns.value += 1;
  usedTools.value = Math.min(maxToolCalls.value, usedTools.value + toolsInTurn);
  if (verifyNow) factsVerified.value = true;
}

function resetAgentLoop() {
  usedTurns.value = 0;
  usedTools.value = 0;
  factsVerified.value = false;
}

/* ===== 6. Trace Events & Golden Reconciliation ===== */
const regions = [
  { name: "North", amount: "24.00" },
  { name: "Central", amount: "41.95" },
  { name: "South", amount: "25.50" },
];
const crashBeforeCommit = ref(false);

const totalCents = regions.reduce((acc, r) => acc + Math.round(Number(r.amount) * 100), 0);
const exactTotalStr = (totalCents / 100).toFixed(2);
</script>

<template>
  <section v-if="inferred" class="math-lab ml-lab wf-lab" aria-label="Phòng thí nghiệm Tool và Workflow tương tác">
    <div class="math-lab-head">
      <div>
        <span class="eyebrow">PHÒNG THÍ NGHIỆM TOOL, WORKFLOW & AGENT CÓ GIỚI HẠN</span>
        <h3>Kiểm chứng hợp đồng tool, trạng thái duyệt, retry, khóa phiên bản và ngân sách agent</h3>
      </div>
      <div class="math-lab-tabs" role="tablist">
        <button
          v-for="opt in LAB_OPTIONS"
          :key="opt.id"
          role="tab"
          :aria-selected="activeMode === opt.id"
          :class="{ active: activeMode === opt.id }"
          @click="activeMode = opt.id"
        >
          {{ opt.label }}
        </button>
      </div>
    </div>

    <!-- 1. Tool Proposal & Allowlist -->
    <div v-if="activeMode === 'tool-contract'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button
            v-for="(item, key) in PROPOSALS"
            :key="key"
            :class="{ active: proposalKey === key }"
            @click="proposalKey = key as ProposalKey"
          >
            {{ item.label }}
          </button>
        </div>
        <p class="math-lab-note">
          <strong>Nguyên tắc:</strong> Model chỉ trả <strong>JSON đề xuất</strong>; phía ứng dụng mới kiểm tra <em>Step Allowlist → Schema → Trusted Context</em> rồi mới quyết định có chạy handler hay không.
        </p>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div class="dl-shape-card">
          <small>Model đề xuất</small>
          <code>{{ PROPOSALS[proposalKey].tool }}</code>
        </div>
        <div class="dl-shape-card">
          <small>Arguments</small>
          <code>{{ PROPOSALS[proposalKey].args }}</code>
        </div>
        <div
          class="dl-layer-row"
          :class="{ trainable: PROPOSALS[proposalKey].allowed, frozen: !PROPOSALS[proposalKey].allowed }"
          :style="!PROPOSALS[proposalKey].allowed ? 'background:#fef2f2;border-color:#fecaca;color:#991b1b' : ''"
        >
          <span>{{ PROPOSALS[proposalKey].reason }}</span>
          <strong>{{ PROPOSALS[proposalKey].status }}</strong>
        </div>
      </div>
    </div>

    <!-- 2. State Machine & Review -->
    <div v-else-if="activeMode === 'state-machine'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button class="active" @click="advanceState">Advance 1 bước</button>
          <button @click="submitReview(true)">Approve (Duyệt)</button>
          <button @click="submitReview(false)">Reject (Từ chối)</button>
          <button @click="resetStateMachine">Đặt lại</button>
        </div>
        <label class="lab-check">
          <input v-model="reviewHashMatches" type="checkbox" />
          <span>Hash bản nháp khớp với bản người duyệt vừa xem (<code>{{ draftHash }}</code>)</span>
        </label>
        <p class="math-lab-note">{{ stateMsg }}</p>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div
          v-for="st in ['created', 'validated', 'drafted', 'awaiting_review', 'completed', 'rejected']"
          :key="st"
          class="dl-layer-row"
          :class="{ trainable: runState === st, frozen: runState !== st }"
        >
          <span>Trạng thái <code>{{ st }}</code></span>
          <strong>{{ runState === st ? "HIỆN TẠI" : "—" }}</strong>
        </div>
      </div>
    </div>

    <!-- 3. Retry & Timeout -->
    <div v-else-if="activeMode === 'retry-backoff'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button :class="{ active: failureType === 'transient_503' }" @click="failureType = 'transient_503'">
            Lỗi tạm thời (503 / Timeout)
          </button>
          <button :class="{ active: failureType === 'dup_order_id' }" @click="failureType = 'dup_order_id'">
            Lỗi dữ liệu (trùng order_id)
          </button>
        </div>
        <div class="lab-preset-row">
          <button :class="{ active: effectKind === 'read_only' }" @click="effectKind = 'read_only'">
            Tool chỉ đọc / thuần túy
          </button>
          <button :class="{ active: effectKind === 'send_email' }" @click="effectKind = 'send_email'">
            Tool gửi email (tác dụng ngoài)
          </button>
        </div>
        <label>
          <span><code>max_attempts</code> = <strong>{{ maxAttempts }}</strong> lần chạy handler tối đa</span>
          <input v-model.number="maxAttempts" type="range" min="1" max="5" step="1" />
        </label>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div
          class="dl-layer-row"
          :class="{ trainable: retryPlan.shouldRetry }"
          :style="!retryPlan.shouldRetry ? 'background:#fef2f2;border-color:#fecaca;color:#991b1b' : ''"
        >
          <span>{{ retryPlan.detail }}</span>
          <strong>{{ retryPlan.verdict }}</strong>
        </div>
        <p class="math-lab-note">
          Lưu ý: <strong>Client timeout KHÔNG chứng minh thao tác ghi bên ngoài chưa xảy ra</strong> — server ngoài có thể đã gửi email xong rồi mới đứt mạng trước khi trả ACK!
        </p>
      </div>
    </div>

    <!-- 4. Idempotency & Optimistic Lock -->
    <div v-else-if="activeMode === 'idempotency-lock'" class="math-lab-grid">
      <div class="math-lab-controls">
        <div class="lab-preset-row">
          <button :class="{ active: idemScenario === 'same_payload' }" @click="idemScenario = 'same_payload'">
            Trùng Key + Cùng Payload
          </button>
          <button :class="{ active: idemScenario === 'diff_payload' }" @click="idemScenario = 'diff_payload'">
            Trùng Key + Khác Payload
          </button>
          <button :class="{ active: idemScenario === 'concurrent_v0' }" @click="idemScenario = 'concurrent_v0'">
            2 Request cùng version=0
          </button>
        </div>
        <p class="math-lab-note">
          Mỗi lần retry phải gửi lại <strong>cùng một `Idempotency-Key`</strong> của tác vụ đó (tạo key mới ở mỗi retry sẽ làm hỏng mục đích chống trùng!).
        </p>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div class="dl-layer-row trainable">
          <span>{{ idemOutcome.req1 }}</span>
          <strong>REQ #1</strong>
        </div>
        <div
          class="dl-layer-row"
          :class="{ trainable: idemOutcome.safe }"
          :style="!idemOutcome.safe ? 'background:#fef2f2;border-color:#fecaca;color:#991b1b' : ''"
        >
          <span>{{ idemOutcome.req2 }}</span>
          <strong>REQ #2</strong>
        </div>
      </div>
    </div>

    <!-- 5. Bounded Agent Loop -->
    <div v-else-if="activeMode === 'bounded-agent'" class="math-lab-grid">
      <div class="math-lab-controls">
        <label>
          <span><code>max_turns</code> = <strong>{{ maxTurns }}</strong> · <code>max_tool_calls</code> = <strong>{{ maxToolCalls }}</strong></span>
          <input v-model.number="maxToolCalls" type="range" min="2" max="6" step="1" />
        </label>
        <div class="lab-preset-row">
          <button class="active" @click="runAgentTurn(2, false)">1 Turn gọi 2 tools (chưa xong)</button>
          <button @click="runAgentTurn(1, true)">1 Turn xác minh xong facts</button>
          <button @click="resetAgentLoop">Đặt lại</button>
        </div>
        <div class="math-lab-metrics">
          <div>
            <small>Turns đã dùng</small>
            <strong>{{ usedTurns }} / {{ maxTurns }}</strong>
          </div>
          <div>
            <small>Tool calls đã dùng</small>
            <strong>{{ usedTools }} / {{ maxToolCalls }}</strong>
          </div>
        </div>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div class="dl-layer-row" :class="{ trainable: factsVerified, frozen: !factsVerified }">
          <span>{{ agentStatus }}</span>
          <strong>{{ factsVerified ? "VERIFIED" : "BOUNDED" }}</strong>
        </div>
        <p class="math-lab-note">
          Một turn có thể chứa nhiều tool call song song. Và <strong><code>model_finished</code> KHÔNG tự chứng minh facts đầy đủ hay đã publish</strong> — ứng dụng vẫn phải kiểm chứng kết quả!
        </p>
      </div>
    </div>

    <!-- 6. Trace & Reconciliation -->
    <div v-else class="math-lab-grid">
      <div class="math-lab-controls">
        <label class="lab-check">
          <input v-model="crashBeforeCommit" type="checkbox" />
          <span>Mô phỏng <strong>crash ngay sau INSERT trước khi COMMIT</strong> SQLite</span>
        </label>
        <div class="math-lab-metrics">
          <div>
            <small>Tổng đối chiếu Golden (Decimal)</small>
            <strong>{{ exactTotalStr }} USD</strong>
          </div>
          <div>
            <small>Trạng thái DB sau sự cố</small>
            <strong>{{ crashBeforeCommit ? "ROLLBACK (0 bản ghi dở)" : "COMMITTED (nhất quán)" }}</strong>
          </div>
        </div>
        <p class="math-lab-note">
          <code>24.00 + 41.95 + 25.50 = 91.45 USD</code>. Trong trace, sự kiện <code>requested</code> chỉ chứng minh ta đã gửi yêu cầu — <strong>chưa chứng minh effect đã <code>confirmed</code></strong>!
        </p>
      </div>
      <div class="math-lab-visual dl-layer-stack">
        <div v-for="r in regions" :key="r.name" class="dl-shape-card">
          <small>Khu vực {{ r.name }}</small>
          <code>Decimal("{{ r.amount }}") USD</code>
        </div>
        <div
          class="dl-layer-row"
          :class="{ trainable: !crashBeforeCommit }"
          :style="crashBeforeCommit ? 'background:#fff7ed;border-color:#fed7aa;color:#9a3412' : ''"
        >
          <span>
            {{
              crashBeforeCommit
                ? "Crash trước commit → SQLite rollback toàn bộ transaction; không tạo trạng thái nửa vời (và event chưa commit cũng mất theo)."
                : "Publication + completed + audit event commit đồng thời trong cùng 1 transaction."
            }}
          </span>
          <strong>{{ crashBeforeCommit ? "ROLLED BACK" : "ATOMIC OK" }}</strong>
        </div>
      </div>
    </div>
  </section>
</template>
