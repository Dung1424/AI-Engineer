import { computed, onBeforeUnmount, ref } from "vue";
import { api, ApiError, isActive } from "../services/api";
import type { Pending, Provider, RunDetail, Workspace } from "../types";
const defaultGoal =
  "Đọc ticket, đối chiếu quy định và tải nhóm, rồi đề xuất phân công phù hợp để tôi duyệt.";
export function useWorkspace() {
  const workspace = ref<Workspace | null>(null),
    provider = ref<Provider | null>(null),
    run = ref<RunDetail | null>(null);
  const ticketId = ref("TK-1001"),
    goal = ref(defaultGoal),
    mode = ref<"demo" | "ollama">("demo");
  const busy = ref(""),
    error = ref(""),
    notice = ref(""),
    pending = ref<Pending | null>(null);
  const tab = ref<"trace" | "proposal" | "receipt" | "sources">("trace");
  const ticket = computed(() =>
    workspace.value?.tickets.find((t) => t.id === ticketId.value),
  );
  const dirty = computed(() => goal.value !== defaultGoal);
  const locked = computed(() => !!busy.value || !!pending.value);
  let generation = 0,
    timer: ReturnType<typeof setTimeout> | undefined;
  const stop = () => {
    if (timer) clearTimeout(timer);
    timer = undefined;
    generation++;
  };
  function schedule(token: number) {
    if (isActive(run.value?.status) && token === generation)
      timer = setTimeout(() => poll(token), 1000);
  }
  async function poll(token: number) {
    if (busy.value) {
      schedule(token);
      return;
    }
    const id = run.value?.id;
    if (!id) return;
    try {
      const [detail, summary] = await Promise.all([
        api.run(id),
        api.workspace(),
      ]);
      if (token !== generation || run.value?.id !== id) return;
      const previous = run.value?.status;
      run.value = detail;
      workspace.value = summary;
      if (previous !== detail.status && detail.status === "awaiting_review") {
        notice.value = "Đề xuất đã sẵn sàng. Đọc nội dung trước khi duyệt.";
        tab.value = "proposal";
      }
      if (detail.status === "completed") tab.value = "receipt";
      schedule(token);
    } catch (caught) {
      if (token === generation)
        error.value =
          caught instanceof Error
            ? caught.message
            : "Chưa đọc được trạng thái. Bấm tải lại để tiếp tục theo dõi.";
    }
  }
  async function action(label: string, fn: () => Promise<void>) {
    if (busy.value) return false;
    busy.value = label;
    error.value = "";
    notice.value = "";
    try {
      await fn();
      return true;
    } catch (caught) {
      error.value =
        caught instanceof Error ? caught.message : "Yêu cầu chưa hoàn tất.";
      return false;
    } finally {
      busy.value = "";
    }
  }
  function guard() {
    return (
      !dirty.value ||
      window.confirm("Bỏ mục tiêu đang soạn để chuyển nội dung khác?")
    );
  }
  async function openRun(id: string) {
    stop();
    const token = generation;
    const detail = await api.run(id);
    if (token !== generation) return;
    run.value = detail;
    ticketId.value = detail.ticket_id;
    goal.value = defaultGoal;
    tab.value =
      detail.status === "awaiting_review"
        ? "proposal"
        : detail.status === "completed"
          ? "receipt"
          : "trace";
    schedule(token);
  }
  async function load() {
    if (locked.value) return false;
    return action("Đang tải workspace…", async () => {
      const [summary, model] = await Promise.all([
        api.workspace(),
        api.provider(),
      ]);
      workspace.value = summary;
      provider.value = model;
      if (run.value) await openRun(run.value.id);
    });
  }
  async function selectTicket(id: string) {
    if (locked.value || !guard()) return false;
    stop();
    ticketId.value = id;
    run.value = null;
    goal.value = defaultGoal;
    error.value = "";
    notice.value = "";
    return true;
  }
  async function selectRun(id: string) {
    if (locked.value || !guard()) return false;
    return action("Đang mở lần chạy…", () => openRun(id));
  }
  async function send(command: Pending) {
    pending.value = command;
    let ack: { run_id: string };
    try {
      ack =
        command.kind === "start"
          ? await api.start(command.body)
          : await api.decide(command.id, command.body);
      pending.value = null;
    } catch (caught) {
      if (
        caught instanceof ApiError &&
        caught.status >= 400 &&
        caught.status < 500
      )
        pending.value = null;
      throw caught;
    }
    await openRun(ack.run_id);
    workspace.value = await api.workspace();
    notice.value =
      command.kind === "start"
        ? "Đã tạo lần chạy. Các bước sẽ được lưu vào nhật ký."
        : "Đã nhận quyết định của bạn; đang tiếp tục từ checkpoint.";
  }
  async function start() {
    if (locked.value) return false;
    if (goal.value.trim().length < 15) {
      error.value = "Viết mục tiêu từ 15 đến 1200 ký tự.";
      return false;
    }
    const body = {
      request_id: crypto.randomUUID().replaceAll("-", ""),
      ticket_id: ticketId.value,
      goal: goal.value.trim(),
      mode: mode.value,
    };
    return action("Đang tạo tác vụ…", () => send({ kind: "start", body }));
  }
  async function decide(decision: "approve" | "reject") {
    if (locked.value || run.value?.status !== "awaiting_review") return false;
    const id = run.value.id,
      body = {
        request_id: crypto.randomUUID().replaceAll("-", ""),
        proposal_hash: run.value.proposal_hash,
        decision,
      };
    return action("Đang lưu quyết định…", () =>
      send({ kind: "decision", id, body }),
    );
  }
  async function confirmPending() {
    if (!pending.value || busy.value) return false;
    const command = JSON.parse(JSON.stringify(pending.value)) as Pending;
    return action("Đang xác nhận yêu cầu cũ…", () => send(command));
  }
  async function retry() {
    if (locked.value || !run.value) return false;
    const id = run.value.id;
    return action("Đang tiếp tục checkpoint…", async () => {
      try {
        await api.retry(id);
      } catch (caught) {
        const current = await api.run(id);
        if (
          current.status === "failed" ||
          current.status === "interrupted" ||
          (caught instanceof ApiError &&
            caught.status >= 400 &&
            caught.status < 500)
        )
          throw caught;
      }
      await openRun(id);
    });
  }
  function beforeUnload(event: BeforeUnloadEvent) {
    if (dirty.value || pending.value) {
      event.preventDefault();
      event.returnValue = "";
    }
  }
  window.addEventListener("beforeunload", beforeUnload);
  onBeforeUnmount(() => {
    stop();
    window.removeEventListener("beforeunload", beforeUnload);
  });
  return {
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
    dirty,
    locked,
    load,
    selectTicket,
    selectRun,
    start,
    decide,
    confirmPending,
    retry,
  };
}
