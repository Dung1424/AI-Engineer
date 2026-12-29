<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";
import { api } from "./services/api";
import type {
  BenchmarkSummary,
  FolderGroup,
  HealthReady,
  HistoryItem,
  MergeDecision,
  ReviewFinding,
  ReviewReport,
  SamplePrMeta,
  ScopeProfile,
  Severity,
} from "./types";

type SourceTab = "upload" | "repo" | "paste";
type ResultTab = "findings" | "code" | "details";

const IGNORED_SEGMENTS = new Set([
  ".git",
  "node_modules",
  ".venv",
  "venv",
  "__pycache__",
  "dist",
  "build",
  "out",
  "bin",
  "obj",
  "Pods",
  "DerivedData",
  ".gradle",
  ".dart_tool",
  ".angular",
  ".expo",
  ".next",
  ".nuxt",
  ".output",
  ".svelte-kit",
  ".turbo",
  ".cache",
  ".npm-cache",
  ".parcel-cache",
  "cmake-build-debug",
  "cmake-build-release",
  "coverage",
  "htmlcov",
  "storybook-static",
  "runtime",
  "target",
  "vendor",
  "outputs",
]);

const NON_PROD_DIRS = new Set([
  "test",
  "tests",
  "__tests__",
  "spec",
  "specs",
  "e2e",
  "fixtures",
  "mocks",
  "__mocks__",
  "generated",
  "migrations",
  "alembic",
  "storybook",
  "stories",
  "examples",
  "docs",
  "benchmarks",
  "public",
  "static",
  "assets",
  "storage",
  "bootstrap",
  "lang",
  "locales",
  "i18n",
  "ckeditor",
  "ckeditor4",
  "tinymce",
  "swagger",
  "api-docs",
  "third_party",
  "third-party",
  "external",
]);

const CODE_EXTS = new Set([
  ".zip",
  ".py",
  ".php",
  ".ts",
  ".tsx",
  ".js",
  ".jsx",
  ".vue",
  ".svelte",
  ".astro",
  ".go",
  ".java",
  ".kt",
  ".kts",
  ".cs",
  ".swift",
  ".dart",
  ".rb",
  ".rs",
  ".scala",
  ".c",
  ".h",
  ".cpp",
  ".cc",
  ".cxx",
  ".hpp",
  ".sql",
  ".graphql",
  ".gql",
  ".proto",
  ".tf",
  ".sh",
  ".yml",
  ".yaml",
]);

const MANIFEST_FILENAMES = new Set([
  "package.json",
  "composer.json",
  "requirements.txt",
  "requirements-dev.txt",
  "requirements-prod.txt",
  "pyproject.toml",
  "go.mod",
  "cargo.toml",
  "pubspec.yaml",
]);

function isManifestName(name: string): boolean {
  const low = name.toLowerCase();
  return MANIFEST_FILENAMES.has(low) || low.endsWith(".csproj");
}

const NON_PROD_FILE_RE =
  /(?:^test_.*|_test\.[^.]+$|\.(?:test|spec|stories|d|min|bundle|chunk|generated)\.[^.]+$|conftest\.py$)/i;
const SECURITY_CRITICAL_RE =
  /(?:auth|login|session|token|jwt|security|permission|rbac|policy|guard|middleware|route|routes|router|api|endpoint|controller|controllers|handler|service|services|payment|billing|order|db|database|store|repo|repository|query|sql|model|models|server|main|app\/http|config|upload|exec|shell)/i;

const SAMPLE_SNIPPET = `import sqlite3, httpx

API_KEY = "sk-live-9876543210abcdef9876543210"

def get_orders(conn, order_id, user_ids):
    cur = conn.cursor()
    cur.execute(f"SELECT * FROM orders WHERE id = '{order_id}'")
    rows = []
    for uid in user_ids:
        rows.append(cur.execute("SELECT name FROM users WHERE id = ?", (uid,)).fetchone())
    httpx.get("https://api.example.com/notify")
    return rows
`;

interface QueuedEntry {
  file: File;
  path: string;
  relPath: string;
  folder: string;
  isZip: boolean;
  isProd: boolean;
  isCritical: boolean;
}

const health = ref<HealthReady | null>(null);
const samples = ref<SamplePrMeta[]>([]);
const history = ref<HistoryItem[]>([]);
const activeReport = ref<ReviewReport | null>(null);
const benchmark = ref<BenchmarkSummary | null>(null);

const sourceTab = ref<SourceTab>("upload");
const resultTab = ref<ResultTab>("findings");
const useAi = ref(true);
const loading = ref(false);
const runningBenchmark = ref(false);
const errorText = ref("");
const copiedMarkdown = ref(false);
const dragging = ref(false);

const queuedFiles = ref<QueuedEntry[]>([]);
const uploadLabel = ref("");
const uploadScope = ref<ScopeProfile>("production_code");
const selectedUploadFolders = ref<string[]>([]);
const pickingFolder = ref(false);
const pickingStatus = ref("");
const folderInputRef = ref<HTMLInputElement | null>(null);
const fileInputRef = ref<HTMLInputElement | null>(null);

const repoTarget = ref("");
const repoScanMode = ref<"full_repo" | "git_diff">("full_repo");
const repoScope = ref<ScopeProfile>("production_code");
const gitScope = ref<"working" | "staged" | "last_commit">("working");
const previewFolders = ref<FolderGroup[]>([]);
const selectedRepoFolders = ref<string[]>([]);
const loadingPreview = ref(false);

const selectedSampleId = ref("");
const pastedCode = ref(SAMPLE_SNIPPET);

const severityFilter = ref<Severity | "all">("all");
const selectedFilePath = ref("");

// Trạng thái tiến trình trực quan 4 bước khi tải lên & phân tích
const scanJobLabel = ref("");
const scanSubStatus = ref("");
const scanStageIndex = ref(0);
const scanElapsedMs = ref(0);
let scanTimer: ReturnType<typeof setInterval> | null = null;

const scanSteps = computed(() => [
  {
    title: "Nạp & tách mã nguồn",
    desc: scanSubStatus.value || "Lọc đúng phạm vi, ánh xạ số dòng & dựng đồ thị AST Callers",
  },
  {
    title: "Quét tĩnh & kiểm tra CVE (0 AI)",
    desc: "Chạy 16 nhóm luật đa ngôn ngữ + tra lỗ hổng thư viện qua OSV.dev",
  },
  {
    title: useAi.value
      ? `Phân tích sâu bằng ${shortModelName(health.value?.model)}`
      : "Phân tích Heuristic cục bộ",
    desc: useAi.value
      ? "Chạy đa lô song song rà soát IDOR, Race Condition & lỗi logic khó"
      : "Rà soát mẫu N+1 Query & tác động AST hoàn toàn offline",
  },
  {
    title: "Xác minh Grounding & tạo báo cáo",
    desc: "Khớp 100% số dòng thực, lọc lỗi ảo & tổng hợp kiến trúc Repo",
  },
]);

const scanProgressPct = computed(() => {
  if (!loading.value) return 0;
  const sec = scanElapsedMs.value / 1000;
  if (scanStageIndex.value === 0) return Math.min(22, 8 + sec * 12);
  if (scanStageIndex.value === 1) return Math.min(48, 26 + sec * 8);
  if (scanStageIndex.value === 2) return Math.min(86, 52 + Math.min(34, sec * 3.2));
  return 94;
});

function startScanProgress(label: string, initialSub = "") {
  scanJobLabel.value = label;
  scanSubStatus.value = initialSub;
  scanStageIndex.value = 0;
  scanElapsedMs.value = 0;
  loading.value = true;
  errorText.value = "";
  const startedAt = Date.now();
  if (scanTimer) clearInterval(scanTimer);
  scanTimer = setInterval(() => {
    const elapsed = Date.now() - startedAt;
    scanElapsedMs.value = elapsed;
    if (scanStageIndex.value < 1 && elapsed >= 650) {
      scanStageIndex.value = 1;
    } else if (scanStageIndex.value < 2 && elapsed >= 1800) {
      scanStageIndex.value = 2;
    } else if (scanStageIndex.value < 3 && elapsed >= (useAi.value ? 8500 : 2800)) {
      scanStageIndex.value = 3;
    }
  }, 120);
}

function stopScanProgress() {
  if (scanTimer) {
    clearInterval(scanTimer);
    scanTimer = null;
  }
  loading.value = false;
  scanSubStatus.value = "";
}

onBeforeUnmount(() => {
  if (scanTimer) clearInterval(scanTimer);
});

const isGithubTarget = computed(() =>
  repoTarget.value.trim().toLowerCase().startsWith("https://github.com/"),
);

const uploadFolderGroups = computed(() => {
  const map = new Map<string, { folder: string; total: number; prod: number }>();
  for (const item of queuedFiles.value) {
    if (item.isZip) continue;
    const cur = map.get(item.folder) ?? { folder: item.folder, total: 0, prod: 0 };
    cur.total += 1;
    if (item.isProd) cur.prod += 1;
    map.set(item.folder, cur);
  }
  return Array.from(map.values()).sort((a, b) => {
    if ((a.prod > 0) !== (b.prod > 0)) return a.prod > 0 ? -1 : 1;
    return b.prod - a.prod || a.folder.localeCompare(b.folder);
  });
});

const uploadSelectedFiles = computed(() => {
  if (queuedFiles.value.length === 1 && queuedFiles.value[0]?.isZip) {
    return queuedFiles.value;
  }
  const folderSet = new Set(selectedUploadFolders.value);
  return queuedFiles.value.filter((item) => {
    if (item.isZip) return true;
    if (uploadFolderGroups.value.length > 1 && !folderSet.has(item.folder)) return false;
    if (uploadScope.value === "all_code") return true;
    if (uploadScope.value === "security_critical") return item.isCritical;
    return item.isProd;
  });
});

const filteredFindings = computed(() => {
  const list = activeReport.value?.findings ?? [];
  if (severityFilter.value === "all") return list;
  return list.filter((item) => item.severity === severityFilter.value);
});

const severityCounts = computed(() => {
  const counts = { critical: 0, high: 0, medium: 0, low: 0 };
  for (const f of activeReport.value?.findings ?? []) {
    counts[f.severity] += 1;
  }
  return counts;
});

const findingsByFile = computed(() => {
  const counts = new Map<string, number>();
  for (const item of activeReport.value?.findings ?? []) {
    counts.set(item.file, (counts.get(item.file) ?? 0) + 1);
  }
  return counts;
});

const findingsByFileLine = computed(() => {
  const map = new Map<string, ReviewFinding[]>();
  for (const item of activeReport.value?.findings ?? []) {
    const key = `${item.file}:${item.line}`;
    const bucket = map.get(key) ?? [];
    bucket.push(item);
    map.set(key, bucket);
  }
  return map;
});

const activeFileObj = computed(() => {
  const files = activeReport.value?.files ?? [];
  if (!files.length) return null;
  return files.find((f) => f.path === selectedFilePath.value) ?? files[0]!;
});

function decisionLabel(decision: MergeDecision): string {
  if (decision === "BLOCK") return "Chặn merge";
  if (decision === "COMMENT") return "Cần xem lại";
  return "Đạt chuẩn";
}

function severityLabel(severity: Severity): string {
  if (severity === "critical") return "Nghiêm trọng";
  if (severity === "high") return "Cao";
  if (severity === "medium") return "Trung bình";
  return "Thấp";
}

function shortModelName(modelId: string | undefined): string {
  if (!modelId) return "Cloudflare AI";
  const tail = modelId.split("/").pop() ?? modelId;
  if (tail.includes("qwen2.5-coder")) return "Qwen2.5-Coder 32B";
  if (tail.includes("llama-3.3-70b")) return "Llama 3.3 70B";
  return tail;
}

function sourceLabel(source: ReviewFinding["source"]): string {
  if (source === "static") return "Quét tĩnh";
  if (source === "ast") return "AST";
  return "AI Review";
}

function lineFindings(filePath: string, lineNumber: number | null): ReviewFinding[] {
  if (lineNumber === null) return [];
  return findingsByFileLine.value.get(`${filePath}:${lineNumber}`) ?? [];
}

function toggleUploadFolder(folder: string) {
  if (selectedUploadFolders.value.includes(folder)) {
    selectedUploadFolders.value = selectedUploadFolders.value.filter((f) => f !== folder);
  } else {
    selectedUploadFolders.value = [...selectedUploadFolders.value, folder];
  }
}

function toggleRepoFolder(folder: string) {
  if (selectedRepoFolders.value.includes(folder)) {
    selectedRepoFolders.value = selectedRepoFolders.value.filter((f) => f !== folder);
  } else {
    selectedRepoFolders.value = [...selectedRepoFolders.value, folder];
  }
}

function finalizePickedFiles(
  rawList: Array<{ file: File; path: string; isZip: boolean }>,
  rootName: string,
) {
  if (rawList.length === 0) {
    errorText.value =
      "Không thấy tệp .zip hoặc mã nguồn hợp lệ (.py, .php, .ts, .js, .vue, .go, .sql...) trong mục vừa chọn.";
    return;
  }

  const splitAll = rawList.map((r) => r.path.split("/").filter(Boolean));
  const hasCommonRoot =
    splitAll.length > 1 &&
    splitAll.every((p) => p.length > 1 && p[0] === splitAll[0]![0]);

  const entries: QueuedEntry[] = rawList.map((r, idx) => {
    const parts = hasCommonRoot ? splitAll[idx]!.slice(1) : splitAll[idx]!;
    const relPath = parts.join("/");
    const folder =
      parts.length <= 1 ? "." : parts.length === 2 ? parts[0]! : `${parts[0]}/${parts[1]}`;
    const filename = parts[parts.length - 1] ?? "";
    const isManifest = isManifestName(filename);
    const isProd =
      r.isZip ||
      (!parts.slice(0, -1).some((p) => NON_PROD_DIRS.has(p.toLowerCase())) &&
        (isManifest || !NON_PROD_FILE_RE.test(filename)));
    const isCritical = r.isZip || (isProd && (isManifest || SECURITY_CRITICAL_RE.test(relPath)));
    return {
      file: r.file,
      path: r.path,
      relPath,
      folder,
      isZip: r.isZip,
      isProd,
      isCritical,
    };
  });

  errorText.value = "";
  queuedFiles.value = entries;
  const defaultFolders = Array.from(
    new Set(entries.filter((e) => !e.isZip && e.isProd).map((e) => e.folder)),
  );
  selectedUploadFolders.value =
    defaultFolders.length > 0
      ? defaultFolders
      : Array.from(new Set(entries.map((e) => e.folder)));
  uploadLabel.value =
    entries.length === 1
      ? entries[0]!.file.name
      : rootName
        ? rootName
        : `${entries.length} tệp mã nguồn`;
}

/** Dùng File System Access API (showDirectoryPicker) để nhảy qua ngay node_modules/.git/.output — không còn popup 150.000 file của Chrome! */
async function pickRepoFolderSmart() {
  const picker = (window as unknown as { showDirectoryPicker?: (opts?: { mode?: string }) => Promise<FileSystemDirectoryHandle> }).showDirectoryPicker;
  if (typeof picker !== "function") {
    folderInputRef.value?.click();
    return;
  }

  try {
    const dirHandle = await picker({ mode: "read" });
    pickingFolder.value = true;
    pickingStatus.value = `Đang duyệt ${dirHandle.name} (tự bỏ qua node_modules / .git / .output)...`;
    errorText.value = "";

    const rawList: Array<{ file: File; path: string; isZip: boolean }> = [];

    const walk = async (handle: FileSystemDirectoryHandle, prefix: string) => {
      if (rawList.length >= 5000) return;
      const iter = (handle as unknown as {
        entries: () => AsyncIterableIterator<[string, FileSystemHandle]>;
      }).entries();

      for await (const [name, child] of iter) {
        if (rawList.length >= 5000) break;
        if (child.kind === "directory") {
          if (IGNORED_SEGMENTS.has(name) || name.startsWith(".")) {
            continue;
          }
          await walk(child as FileSystemDirectoryHandle, `${prefix}/${name}`);
        } else if (child.kind === "file") {
          const lower = name.toLowerCase();
          const dotIdx = lower.lastIndexOf(".");
          const ext = dotIdx >= 0 ? lower.slice(dotIdx) : "";
          const isZip = ext === ".zip";
          if (lower !== "dockerfile" && !isManifestName(lower) && !CODE_EXTS.has(ext)) continue;

          const file = await (child as FileSystemFileHandle).getFile();
          if (file.size === 0 || (!isZip && file.size > 250_000)) continue;
          rawList.push({ file, path: `${prefix}/${name}`, isZip });
          if (rawList.length % 40 === 0) {
            pickingStatus.value = `Đã tìm thấy ${rawList.length} tệp mã nguồn trong ${dirHandle.name}...`;
          }
        }
      }
    };

    await walk(dirHandle, dirHandle.name);
    finalizePickedFiles(rawList, dirHandle.name);
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return;
    }
    // Nếu môi trường chặn showDirectoryPicker (ví dụ iframe), fallback êm sang input thường
    folderInputRef.value?.click();
  } finally {
    pickingFolder.value = false;
    pickingStatus.value = "";
  }
}

function acceptBrowserFiles(fileList: FileList | null) {
  if (!fileList || fileList.length === 0) return;
  const rawList: Array<{ file: File; path: string; isZip: boolean }> = [];
  let rootName = "";

  for (const file of Array.from(fileList)) {
    const rel = (file.webkitRelativePath || file.name).replace(/\\/g, "/");
    const parts = rel.split("/").filter(Boolean);
    if (!rootName && parts.length > 1) rootName = parts[0]!;
    if (parts.slice(0, -1).some((seg) => IGNORED_SEGMENTS.has(seg))) continue;

    const lower = file.name.toLowerCase();
    const dotIdx = lower.lastIndexOf(".");
    const ext = dotIdx >= 0 ? lower.slice(dotIdx) : "";
    const isZip = ext === ".zip";
    if (lower !== "dockerfile" && !isManifestName(lower) && !CODE_EXTS.has(ext)) continue;
    if (file.size === 0 || (!isZip && file.size > 250_000)) continue;

    rawList.push({ file, path: rel, isZip });
    if (rawList.length >= 5000) break;
  }

  finalizePickedFiles(rawList, rootName);
}

function onDropFiles(ev: DragEvent) {
  dragging.value = false;
  acceptBrowserFiles(ev.dataTransfer?.files ?? null);
}

function applyReport(report: ReviewReport) {
  activeReport.value = report;
  severityFilter.value = "all";
  selectedFilePath.value = report.findings[0]?.file ?? report.files[0]?.path ?? "";
  resultTab.value = "findings";
}

async function jumpToLine(finding: ReviewFinding) {
  selectedFilePath.value = finding.file;
  resultTab.value = "code";
  await nextTick();
  const el = document.getElementById(`code-line-${finding.file}-${finding.line}`);
  el?.scrollIntoView({ behavior: "smooth", block: "center" });
}

async function refreshMeta() {
  const [h, s, r] = await Promise.all([
    api.getHealth(),
    api.listSamples(),
    api.listReviews(),
  ]);
  health.value = h;
  samples.value = s;
  history.value = r;
  if (s.length > 0 && !selectedSampleId.value) {
    selectedSampleId.value = s[0]!.id;
  }
}

async function scanUploadedRepo() {
  const toSend = uploadSelectedFiles.value;
  if (toSend.length === 0) {
    errorText.value = "Hãy chọn ít nhất 1 thư mục hoặc đổi bộ lọc để có tệp cần quét.";
    return;
  }
  const jobTitle = uploadLabel.value ? `Repo ${uploadLabel.value}` : "Quét Repo tải lên";
  startScanProgress(
    `${jobTitle} (${toSend.length} tệp)`,
    `Đang đọc 0/${toSend.length} tệp từ máy...`,
  );
  try {
    const report = await api.uploadRepoReview(
      toSend.map((item) => ({ file: item.file, path: item.path })),
      jobTitle,
      uploadScope.value,
      useAi.value,
      (read, total) => {
        scanSubStatus.value =
          read < total
            ? `Đang đọc ${read}/${total} tệp từ máy...`
            : `Đã đóng gói xong ${total} tệp · đang phân tích trên máy chủ...`;
        if (read >= total && scanStageIndex.value === 0) {
          scanStageIndex.value = 1;
        }
      },
    );
    applyReport(report);
    history.value = await api.listReviews();
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : "Không thể quét repo tải lên.";
  } finally {
    stopScanProgress();
  }
}

async function inspectLocalRepoFolders() {
  const raw = repoTarget.value.trim();
  if (!raw || isGithubTarget.value) return;
  loadingPreview.value = true;
  errorText.value = "";
  try {
    const groups = await api.previewRepoFolders(raw);
    previewFolders.value = groups;
    selectedRepoFolders.value = groups
      .filter((g) => g.selected_by_default)
      .map((g) => g.folder);
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : "Không đọc được danh sách thư mục.";
  } finally {
    loadingPreview.value = false;
  }
}

async function scanRepoOrGithub() {
  const raw = repoTarget.value.trim();
  if (!raw) {
    errorText.value = "Hãy dán link GitHub (https://github.com/...) hoặc đường dẫn thư mục dự án trên máy.";
    return;
  }
  startScanProgress(
    isGithubTarget.value ? `GitHub · ${raw.replace(/^https?:\/\/github\.com\//i, "")}` : raw,
    isGithubTarget.value
      ? "Đang clone nhánh chính (--depth 1) & lọc phạm vi..."
      : "Đang đọc mã nguồn trong thư mục máy...",
  );
  try {
    const payload = isGithubTarget.value
      ? {
          github_url: raw,
          scope_profile: repoScope.value,
          use_ai: useAi.value,
        }
      : {
          repo_path: raw,
          scan_mode: repoScanMode.value,
          scope_profile: repoScope.value,
          include_dirs: previewFolders.value.length > 0 ? selectedRepoFolders.value : [],
          git_scope: gitScope.value,
          use_ai: useAi.value,
        };
    const report = await api.createReview(payload);
    applyReport(report);
    history.value = await api.listReviews();
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : "Không thể quét repo này.";
  } finally {
    stopScanProgress();
  }
}

async function runSampleById(sampleId: string) {
  if (!sampleId) return;
  const sampleTitle = samples.value.find((s) => s.id === sampleId)?.title ?? sampleId;
  startScanProgress(sampleTitle, "Đang tách diff & nạp ngữ cảnh PR mẫu...");
  try {
    const report = await api.createReview({
      sample_id: sampleId,
      use_ai: useAi.value,
    });
    applyReport(report);
    history.value = await api.listReviews();
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : "Không thể chạy mẫu PR.";
  } finally {
    stopScanProgress();
  }
}

async function scanPastedCode() {
  if (!pastedCode.value.trim()) {
    errorText.value = "Hãy dán đoạn code hoặc git diff trước khi quét.";
    return;
  }
  startScanProgress("Đoạn mã dán trực tiếp", "Đang nhận diện ngôn ngữ & tách dòng...");
  try {
    const report = await api.createReview({
      title: "Kiểm tra đoạn mã nhanh",
      diff_text: pastedCode.value,
      use_ai: useAi.value,
    });
    applyReport(report);
    history.value = await api.listReviews();
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : "Không thể quét đoạn mã này.";
  } finally {
    stopScanProgress();
  }
}

async function openHistory(id: string) {
  loading.value = true;
  errorText.value = "";
  try {
    const report = await api.getReview(id);
    applyReport(report);
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : "Không mở được báo cáo cũ.";
  } finally {
    loading.value = false;
  }
}

async function removeHistory(id: string) {
  await api.deleteReview(id);
  history.value = history.value.filter((item) => item.id !== id);
  if (activeReport.value?.id === id) activeReport.value = null;
}

async function clearAllHistory() {
  await api.clearReviews();
  history.value = [];
  activeReport.value = null;
}

async function triggerBenchmark() {
  runningBenchmark.value = true;
  errorText.value = "";
  try {
    benchmark.value = await api.runBenchmark(false);
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : "Không chạy được Golden Benchmark.";
  } finally {
    runningBenchmark.value = false;
  }
}

async function copyMarkdownComment() {
  if (!activeReport.value?.markdown_comment) return;
  try {
    await navigator.clipboard.writeText(activeReport.value.markdown_comment);
    copiedMarkdown.value = true;
    setTimeout(() => {
      copiedMarkdown.value = false;
    }, 2000);
  } catch {
    errorText.value = "Trình duyệt chặn ghi clipboard.";
  }
}

onMounted(async () => {
  try {
    await refreshMeta();
  } catch (err) {
    errorText.value = err instanceof Error ? err.message : "Không kết nối được backend Mây Guard.";
  }
});
</script>

<template>
  <div class="shell">
    <!-- TOPBAR SÁNG GỌN ĐỒNG BỘ HỆ MÂY STUDIO -->
    <header class="topbar">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">
            <path d="M12 3l7 4v5c0 5-3.5 8.5-7 9-3.5-.5-7-4-7-9V7l7-4z" />
            <path d="M9.5 12.2l1.8 1.8 3.6-4" />
          </svg>
        </span>
        <div>
          <h1>Mây <span class="brand-accent">Guard</span></h1>
          <p>Kiểm định mã nguồn & rà soát bảo mật</p>
        </div>
      </div>

      <div class="topbar-actions">
        <span
          class="engine-status"
          :class="health?.cloudflare_ai_ready ? 'ready' : 'offline'"
          :title="health?.cloudflare_ai_ready ? `Soi code: ${health.model} · Tổng quan: ${health.overview_model ?? health.model}` : 'Chạy cục bộ (Offline)'"
        >
          <i />
          {{ health?.cloudflare_ai_ready ? shortModelName(health.model) : "Chế độ cục bộ" }}
        </span>

        <label class="switch-inline">
          <input v-model="useAi" type="checkbox" />
          <span>Phân tích AI</span>
        </label>

        <button
          type="button"
          class="btn-outline"
          :class="{ active: resultTab === 'details' }"
          @click="resultTab = 'details'"
        >
          Lịch sử & Benchmark ({{ history.length }})
        </button>
      </div>
    </header>

    <div class="workspace-frame">
      <!-- CỘT TRÁI: CHỌN NGUỒN & PHẠM VI QUÉT -->
      <aside class="sidebar">
        <div class="segmented" role="tablist">
          <button
            type="button"
            :class="{ active: sourceTab === 'upload' }"
            @click="sourceTab = 'upload'"
          >
            Tải Repo lên
          </button>
          <button
            type="button"
            :class="{ active: sourceTab === 'repo' }"
            @click="sourceTab = 'repo'"
          >
            GitHub / Máy
          </button>
          <button
            type="button"
            :class="{ active: sourceTab === 'paste' }"
            @click="sourceTab = 'paste'"
          >
            Dán code
          </button>
        </div>

        <!-- TAB 1: UPLOAD THƯ MỤC HOẶC FILE .ZIP -->
        <section v-if="sourceTab === 'upload'" class="panel-body">
          <div
            class="dropzone"
            :class="{ dragging }"
            @dragover.prevent="dragging = true"
            @dragleave="dragging = false"
            @drop.prevent="onDropFiles"
          >
            <svg class="drop-icon" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
              <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z" />
            </svg>
            <p class="drop-title">Chọn thư mục dự án hoặc kéo thả <strong>.zip</strong></p>
            <p class="drop-desc">
              Tự bỏ qua thư viện ngoài (<code>node_modules</code>, <code>vendor</code>, <code>public</code>, <code>.venv</code>)
            </p>

            <div class="drop-actions">
              <button
                type="button"
                class="btn-secondary"
                :disabled="pickingFolder || loading"
                @click="pickRepoFolderSmart"
              >
                {{ pickingFolder ? "Đang đọc thư mục..." : "Chọn thư mục Repo" }}
              </button>
              <button
                type="button"
                class="btn-outline"
                :disabled="pickingFolder || loading"
                @click="fileInputRef?.click()"
              >
                Chọn .zip / file
              </button>
            </div>

            <p v-if="pickingStatus" class="picking-status">
              <span class="mini-spinner" />
              {{ pickingStatus }}
            </p>

            <input
              ref="folderInputRef"
              type="file"
              webkitdirectory
              directory
              multiple
              hidden
              @change="acceptBrowserFiles(($event.target as HTMLInputElement).files)"
            />
            <input
              ref="fileInputRef"
              type="file"
              accept=".zip,.py,.php,.ts,.tsx,.js,.jsx,.vue,.svelte,.astro,.go,.java,.kt,.cs,.swift,.dart,.rb,.rs,.scala,.c,.h,.cpp,.hpp,.sql,.graphql,.proto,.tf,.yml,.yaml,.sh,.json,.txt,.toml,.mod,.csproj"
              multiple
              hidden
              @change="acceptBrowserFiles(($event.target as HTMLInputElement).files)"
            />
          </div>

          <div v-if="queuedFiles.length > 0" class="scope-card">
            <div class="scope-header">
              <div>
                <strong>{{ uploadLabel }}</strong>
                <small>
                  {{
                    queuedFiles.length === 1 && queuedFiles[0]?.isZip
                      ? "Tệp .zip · lọc theo phạm vi bên dưới"
                      : `Đang chọn ${uploadSelectedFiles.length} / ${queuedFiles.length} tệp`
                  }}
                </small>
              </div>
              <button
                type="button"
                class="icon-btn"
                title="Bỏ chọn"
                @click="queuedFiles = []; selectedUploadFolders = []; uploadLabel = ''"
              >
                ×
              </button>
            </div>

            <div class="preset-group">
              <button
                type="button"
                :class="{ active: uploadScope === 'production_code' }"
                @click="uploadScope = 'production_code'"
              >
                Code chính
              </button>
              <button
                type="button"
                :class="{ active: uploadScope === 'security_critical' }"
                @click="uploadScope = 'security_critical'"
              >
                API & Bảo mật
              </button>
              <button
                type="button"
                :class="{ active: uploadScope === 'all_code' }"
                @click="uploadScope = 'all_code'"
              >
                Tất cả
              </button>
            </div>

            <div v-if="uploadFolderGroups.length > 1" class="folder-list">
              <label
                v-for="grp in uploadFolderGroups"
                :key="grp.folder"
                class="folder-item"
              >
                <input
                  type="checkbox"
                  :checked="selectedUploadFolders.includes(grp.folder)"
                  @change="toggleUploadFolder(grp.folder)"
                />
                <span class="folder-label">{{ grp.folder }}</span>
                <span class="folder-count">{{ grp.total }}</span>
              </label>
            </div>
          </div>

          <button
            type="button"
            class="btn-primary block"
            :disabled="loading || uploadSelectedFiles.length === 0"
            @click="scanUploadedRepo"
          >
            {{
              loading
                ? "Đang phân tích mã nguồn..."
                : queuedFiles.length === 1 && queuedFiles[0]?.isZip
                  ? "Quét phần đã chọn trong ZIP"
                  : uploadSelectedFiles.length > 0
                    ? `Quét ${uploadSelectedFiles.length} tệp đã chọn`
                    : "Quét Repo ngay"
            }}
          </button>

          <div class="sample-divider">
            <span class="section-caption">Hoặc chạy thử trên PR mẫu</span>
            <div class="sample-picker">
              <select v-model="selectedSampleId">
                <option v-for="s in samples" :key="s.id" :value="s.id">
                  {{ s.title }}
                </option>
              </select>
              <button
                type="button"
                class="btn-outline"
                :disabled="loading || !selectedSampleId"
                @click="runSampleById(selectedSampleId)"
              >
                Thử
              </button>
            </div>
          </div>
        </section>

        <!-- TAB 2: GITHUB / THƯ MỤC MÁY -->
        <section v-else-if="sourceTab === 'repo'" class="panel-body">
          <div class="field-group">
            <label for="repo-target-input">Link GitHub hoặc đường dẫn thư mục máy</label>
            <input
              id="repo-target-input"
              v-model="repoTarget"
              type="text"
              placeholder="https://github.com/owner/repo hoặc /Users/.../my-app"
              @input="previewFolders = []; selectedRepoFolders = []"
            />
          </div>

          <div class="field-group">
            <label>Phạm vi cần quét</label>
            <div class="preset-group">
              <button
                type="button"
                :class="{ active: repoScope === 'production_code' }"
                @click="repoScope = 'production_code'"
              >
                Code chính
              </button>
              <button
                type="button"
                :class="{ active: repoScope === 'security_critical' }"
                @click="repoScope = 'security_critical'"
              >
                API & Bảo mật
              </button>
              <button
                type="button"
                :class="{ active: repoScope === 'all_code' }"
                @click="repoScope = 'all_code'"
              >
                Tất cả
              </button>
            </div>
          </div>

          <template v-if="!isGithubTarget">
            <div class="field-group">
              <label for="scan-mode-select">Kiểu quét</label>
              <select id="scan-mode-select" v-model="repoScanMode">
                <option value="full_repo">Quét theo phạm vi & thư mục chọn</option>
                <option value="git_diff">Chỉ quét thay đổi Git (PR Diff)</option>
              </select>
            </div>

            <div v-if="repoScanMode === 'full_repo'" class="field-group">
              <button
                type="button"
                class="btn-outline block"
                :disabled="loadingPreview || !repoTarget.trim()"
                @click="inspectLocalRepoFolders"
              >
                {{ loadingPreview ? "Đang đọc cây thư mục..." : "Chọn thư mục con cụ thể" }}
              </button>

              <div v-if="previewFolders.length > 0" class="folder-list">
                <label
                  v-for="grp in previewFolders"
                  :key="grp.folder"
                  class="folder-item"
                >
                  <input
                    type="checkbox"
                    :checked="selectedRepoFolders.includes(grp.folder)"
                    @change="toggleRepoFolder(grp.folder)"
                  />
                  <span class="folder-label">{{ grp.folder }}</span>
                  <span class="folder-count">{{ grp.total_files }}</span>
                </label>
              </div>
            </div>

            <div v-else class="field-group">
              <label for="git-scope-select">Phạm vi Git Diff</label>
              <select id="git-scope-select" v-model="gitScope">
                <option value="working">Thay đổi chưa commit (git diff)</option>
                <option value="staged">File đã stage (git diff --cached)</option>
                <option value="last_commit">Commit gần nhất (HEAD)</option>
              </select>
            </div>
          </template>

          <p v-else class="helper-text">
            Hệ thống tải nhanh nhánh chính (<code>--depth 1</code>), lọc đúng phạm vi đã chọn rồi tự dọn bản tạm sau khi quét xong.
          </p>

          <button
            type="button"
            class="btn-primary block"
            :disabled="loading"
            @click="scanRepoOrGithub"
          >
            {{
              loading
                ? "Đang tải & phân tích..."
                : isGithubTarget
                  ? "Quét kho GitHub này"
                  : "Quét phần đã chọn"
            }}
          </button>
        </section>

        <!-- TAB 3: DÁN CODE NHANH -->
        <section v-else class="panel-body">
          <div class="field-group">
            <label for="paste-code-area">Dán mã nguồn bất kỳ (Python / JS / PHP / Go / Java / C# / Mobile...) hoặc Git Diff</label>
            <textarea
              id="paste-code-area"
              v-model="pastedCode"
              rows="13"
              spellcheck="false"
              placeholder="Dán đoạn mã bạn muốn kiểm tra nhanh..."
            />
          </div>

          <button
            type="button"
            class="btn-primary block"
            :disabled="loading"
            @click="scanPastedCode"
          >
            {{ loading ? "Đang kiểm tra..." : "Quét đoạn code này" }}
          </button>
        </section>
      </aside>

      <!-- KHU VỰC CHÍNH: GỌN SẠCH, CUỘN ĐỘC LẬP -->
      <main class="main-stage">
        <div v-if="errorText" class="banner-error">
          {{ errorText }}
        </div>

        <!-- MÀN HÌNH TIẾN TRÌNH TRỰC QUAN 4 TẦNG KHI ĐANG QUÉT -->
        <section v-if="loading" class="progress-stage" aria-live="polite">
          <div class="progress-card">
            <div class="progress-top">
              <div class="progress-title-wrap">
                <span class="pulse-ring" aria-hidden="true"><span /></span>
                <div>
                  <span class="progress-eyebrow">ĐANG KIỂM ĐỊNH MÃ NGUỒN</span>
                  <h2>{{ scanJobLabel || "Đang phân tích..." }}</h2>
                </div>
              </div>
              <div class="elapsed-pill">
                {{ (scanElapsedMs / 1000).toFixed(1) }}s
              </div>
            </div>

            <div class="progress-track">
              <div class="progress-fill" :style="{ width: `${scanProgressPct.toFixed(0)}%` }" />
            </div>

            <ol class="step-tracker">
              <li
                v-for="(step, idx) in scanSteps"
                :key="step.title"
                :class="{
                  done: idx < scanStageIndex,
                  active: idx === scanStageIndex,
                  pending: idx > scanStageIndex,
                }"
              >
                <span class="step-bullet" aria-hidden="true">
                  <svg
                    v-if="idx < scanStageIndex"
                    width="13"
                    height="13"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="2.8"
                  >
                    <path d="M5 13l4 4L19 7" />
                  </svg>
                  <span v-else-if="idx === scanStageIndex" class="mini-spinner" />
                  <span v-else class="step-num">{{ idx + 1 }}</span>
                </span>
                <div class="step-copy">
                  <strong>{{ step.title }}</strong>
                  <p>{{ step.desc }}</p>
                </div>
                <span class="step-state">
                  {{ idx < scanStageIndex ? "Xong" : idx === scanStageIndex ? "Đang chạy" : "Chờ" }}
                </span>
              </li>
            </ol>
          </div>

          <div class="skeleton-preview" aria-hidden="true">
            <div class="skel-bar w-40" />
            <div class="skel-card">
              <div class="skel-bar w-65" />
              <div class="skel-bar w-90" />
              <div class="skel-bar w-55" />
            </div>
            <div class="skel-card">
              <div class="skel-bar w-50" />
              <div class="skel-bar w-85" />
            </div>
          </div>
        </section>

        <!-- MÀN HÌNH CHÀO KHI CHƯA QUÉT -->
        <section v-else-if="!activeReport && resultTab !== 'details'" class="empty-hero">
          <div class="empty-icon">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7">
              <path d="M12 3l7 4v5c0 5-3.5 8.5-7 9-3.5-.5-7-4-7-9V7l7-4z" />
              <path d="M9.5 12.2l1.8 1.8 3.6-4" />
            </svg>
          </div>
          <h2>Sẵn sàng kiểm tra kho mã nguồn của bạn</h2>
          <p>
            Chọn thư mục dự án, file <code>.zip</code> hoặc dán link GitHub ở cột bên trái.
            Mây Guard tự tách riêng phần mã chạy thật, rà soát lỗ hổng bảo mật đa ngôn ngữ và dùng
            AI đọc sâu các tệp trọng yếu mà không bịa số dòng.
          </p>
          <div class="empty-actions">
            <button
              type="button"
              class="btn-primary"
              :disabled="loading || !selectedSampleId"
              @click="runSampleById(selectedSampleId)"
            >
              Chạy thử ngay trên PR mẫu #101
            </button>
            <button
              type="button"
              class="btn-outline"
              @click="resultTab = 'details'"
            >
              Mở Lịch sử & Benchmark
            </button>
          </div>
        </section>

        <!-- BÁO CÁO KẾT QUẢ -->
        <template v-else-if="activeReport || resultTab === 'details'">
          <section v-if="activeReport" class="report-header">
            <div class="report-title-row">
              <div class="score-badge" :class="`state-${activeReport.decision.toLowerCase()}`">
                <strong>{{ activeReport.score }}</strong>
                <span>/100</span>
              </div>
              <div class="report-meta">
                <div class="title-line">
                  <span class="decision-pill" :class="`state-${activeReport.decision.toLowerCase()}`">
                    {{ decisionLabel(activeReport.decision) }}
                  </span>
                  <h2>{{ activeReport.title }}</h2>
                </div>
                <p class="report-sub">
                  {{ activeReport.scanned_files_count || activeReport.files.length }} tệp đã quét
                  · {{ activeReport.findings.length }} phát hiện
                  · {{ (activeReport.timings.total_ms / 1000).toFixed(2) }} giây
                </p>
              </div>
            </div>

            <button type="button" class="btn-outline" @click="copyMarkdownComment">
              {{ copiedMarkdown ? "Đã sao chép Markdown" : "Sao chép báo cáo (.md)" }}
            </button>
          </section>

          <nav class="stage-tabs">
            <button
              v-if="activeReport"
              type="button"
              :class="{ active: resultTab === 'findings' }"
              @click="resultTab = 'findings'"
            >
              Lỗi cần sửa
              <span class="tab-badge">{{ activeReport.findings.length }}</span>
            </button>
            <button
              v-if="activeReport"
              type="button"
              :class="{ active: resultTab === 'code' }"
              @click="resultTab = 'code'"
            >
              Xem mã nguồn
              <span class="tab-badge">{{ activeReport.files.length }}</span>
            </button>
            <button
              type="button"
              :class="{ active: resultTab === 'details' }"
              @click="resultTab = 'details'"
            >
              Kỹ thuật & Lịch sử
            </button>
          </nav>

          <!-- TAB 1: TỔNG QUAN + DANH SÁCH LỖI -->
          <section v-if="activeReport && resultTab === 'findings'" class="stage-content">
            <div v-if="activeReport.repo_overview?.architecture_summary" class="summary-card">
              <div class="summary-head">
                <div class="tech-list">
                  <span
                    v-for="tech in activeReport.repo_overview.tech_stack"
                    :key="tech"
                    class="tech-tag"
                  >
                    {{ tech }}
                  </span>
                </div>
                <div class="coverage-badges">
                  <span
                    v-if="(activeReport.repo_overview.dependencies_checked ?? 0) > 0"
                    class="osv-pill"
                    :class="{ warn: (activeReport.repo_overview.cve_findings_count ?? 0) > 0 }"
                  >
                    OSV.dev · {{ activeReport.repo_overview.dependencies_checked }} thư viện
                    ({{ activeReport.repo_overview.cve_findings_count ?? 0 }} CVE)
                  </span>
                  <span class="ai-coverage">
                    {{
                      activeReport.ai_mode === "cloudflare"
                        ? `${shortModelName(activeReport.model_used)} đọc ${activeReport.repo_overview.llm_files_reviewed}/${activeReport.scanned_files_count || activeReport.files.length} tệp (${activeReport.repo_overview.llm_batches_run} lô)`
                        : `Quét tĩnh + AST (${activeReport.repo_overview.total_lines_scanned} dòng)`
                    }}
                  </span>
                </div>
              </div>
              <p class="summary-body">{{ activeReport.repo_overview.architecture_summary }}</p>
              <ol v-if="activeReport.repo_overview.top_priorities.length" class="priority-ol">
                <li v-for="(prio, idx) in activeReport.repo_overview.top_priorities" :key="idx">
                  {{ prio }}
                </li>
              </ol>
            </div>

            <div class="filter-bar">
              <button
                type="button"
                :class="{ active: severityFilter === 'all' }"
                @click="severityFilter = 'all'"
              >
                Tất cả ({{ activeReport.findings.length }})
              </button>
              <button
                v-for="sev in (['critical', 'high', 'medium', 'low'] as const)"
                :key="sev"
                type="button"
                :class="{ active: severityFilter === sev }"
                @click="severityFilter = sev"
              >
                {{ severityLabel(sev) }} ({{ severityCounts[sev] }})
              </button>
            </div>

            <div v-if="filteredFindings.length === 0" class="clean-card">
              Không có vấn đề nào ở mức lọc hiện tại. Mã nguồn sạch và đạt tiêu chuẩn an toàn.
            </div>

            <div v-else class="finding-stack">
              <article
                v-for="finding in filteredFindings"
                :key="finding.id"
                class="finding-item"
                :class="`sev-${finding.severity}`"
              >
                <div class="finding-row-top">
                  <span class="sev-tag" :class="`sev-tag-${finding.severity}`">
                    {{ severityLabel(finding.severity) }}
                  </span>
                  <h3>{{ finding.title }}</h3>
                  <span class="rule-meta">{{ finding.rule_id }} · {{ sourceLabel(finding.source) }}</span>
                </div>

                <div class="finding-path-bar">
                  <code>{{ finding.file }}:{{ finding.line }}</code>
                  <button
                    type="button"
                    class="link-action"
                    @click="jumpToLine(finding)"
                  >
                    Xem trong tệp →
                  </button>
                </div>

                <pre class="snippet-pre">{{ finding.evidence }}</pre>
                <p class="finding-explain">{{ finding.explanation }}</p>

                <div v-if="finding.suggested_patch" class="fix-strip">
                  <strong>Gợi ý sửa:</strong>
                  <code>{{ finding.suggested_patch }}</code>
                </div>
              </article>
            </div>
          </section>

          <!-- TAB 2: XEM MÃ NGUỒN CHIA CỘT GỌN NHƯ IDE -->
          <section v-else-if="activeReport && resultTab === 'code'" class="code-split">
            <div class="file-nav">
              <div class="file-nav-title">Tệp trong báo cáo ({{ activeReport.files.length }})</div>
              <button
                v-for="file in activeReport.files"
                :key="file.path"
                type="button"
                class="file-nav-item"
                :class="{ active: activeFileObj?.path === file.path }"
                @click="selectedFilePath = file.path"
              >
                <span class="file-nav-name" :title="file.path">{{ file.path }}</span>
                <span v-if="findingsByFile.get(file.path)" class="file-issue-dot">
                  {{ findingsByFile.get(file.path) }}
                </span>
              </button>
            </div>

            <div v-if="activeFileObj" class="code-sheet">
              <div class="code-sheet-head">
                <strong>{{ activeFileObj.path }}</strong>
                <span>{{ activeFileObj.language }} · {{ activeFileObj.added_count }} dòng</span>
              </div>

              <div class="code-sheet-body">
                <div v-for="(hunk, hi) in activeFileObj.hunks" :key="hi">
                  <template v-for="(line, li) in hunk.lines" :key="li">
                    <div
                      :id="line.new_line ? `code-line-${activeFileObj.path}-${line.new_line}` : undefined"
                      class="code-line"
                      :class="{
                        flagged: lineFindings(activeFileObj.path, line.new_line).length > 0,
                        removed: line.kind === 'del',
                      }"
                    >
                      <span class="gutter">{{ line.new_line ?? line.old_line ?? "" }}</span>
                      <code class="src">{{ line.content }}</code>
                    </div>

                    <div
                      v-for="issue in lineFindings(activeFileObj.path, line.new_line)"
                      :key="issue.id"
                      class="inline-comment"
                    >
                      <div class="inline-comment-head">
                        <span class="sev-tag" :class="`sev-tag-${issue.severity}`">
                          {{ severityLabel(issue.severity) }}
                        </span>
                        <strong>{{ issue.rule_id }} · {{ issue.title }}</strong>
                      </div>
                      <p>{{ issue.explanation }}</p>
                      <p v-if="issue.suggested_patch" class="inline-patch">
                        Gợi ý: <code>{{ issue.suggested_patch }}</code>
                      </p>
                    </div>
                  </template>
                </div>
              </div>
            </div>
          </section>

          <!-- TAB 3: KỸ THUẬT, GOLDEN BENCHMARK & LỊCH SỬ -->
          <section v-else-if="resultTab === 'details'" class="stage-content">
            <div v-if="activeReport" class="card-panel">
              <h3>Độ trễ 4 tầng xử lý</h3>
              <div class="kpi-grid">
                <div class="kpi-box">
                  <span>T1 · Tách mã & AST</span>
                  <strong>{{ activeReport.timings.t1_diff_ast_ms.toFixed(1) }} ms</strong>
                  <small>{{ activeReport.ast_impacts.length }} hàm/class</small>
                </div>
                <div class="kpi-box">
                  <span>T2 · Quét tĩnh + AST (0 AI)</span>
                  <strong>{{ activeReport.timings.t2_static_ms.toFixed(1) }} ms</strong>
                  <small>15 luật đa ngôn ngữ</small>
                </div>
                <div class="kpi-box">
                  <span>T3 · {{ activeReport.ai_mode === "cloudflare" ? shortModelName(activeReport.model_used) : "Heuristic" }}</span>
                  <strong>{{ activeReport.timings.t3_llm_ms.toFixed(1) }} ms</strong>
                  <small>
                    {{
                      activeReport.ai_mode === "cloudflare"
                        ? `${activeReport.repo_overview?.llm_files_reviewed ?? 0} tệp · ${activeReport.repo_overview?.llm_batches_run ?? 0} lô`
                        : "Chế độ cục bộ"
                    }}
                  </small>
                </div>
                <div class="kpi-box">
                  <span>T4 · Grounding Verifier</span>
                  <strong>{{ activeReport.timings.t4_verify_ms.toFixed(1) }} ms</strong>
                  <small>Lọc {{ activeReport.dropped_hallucinations }} lỗi ảo</small>
                </div>
              </div>

              <div v-if="activeReport.ast_impacts.length > 0" class="ast-section">
                <span class="section-caption">Các hàm/class bị tác động & nơi gọi (AST Blast Radius)</span>
                <div class="ast-list">
                  <span
                    v-for="imp in activeReport.ast_impacts.slice(0, 14)"
                    :key="`${imp.file}-${imp.symbol}-${imp.line}`"
                    class="ast-pill"
                  >
                    <code>{{ imp.symbol }}()</code>
                    <em v-if="imp.callers.length">← {{ imp.callers.join(", ") }}</em>
                  </span>
                </div>
              </div>
            </div>

            <div class="card-panel">
              <div class="panel-head-row">
                <div>
                  <h3>Golden Benchmark (6 PR chuẩn)</h3>
                  <p class="muted-text">Kiểm định tự động Precision / Recall / F1 (4 PR lỗi + 2 PR sạch).</p>
                </div>
                <button
                  type="button"
                  class="btn-secondary"
                  :disabled="runningBenchmark"
                  @click="triggerBenchmark"
                >
                  {{ runningBenchmark ? "Đang chấm..." : "Chạy Benchmark" }}
                </button>
              </div>

              <div v-if="benchmark" class="bench-block">
                <div class="bench-metrics">
                  <span>Đạt <strong>{{ benchmark.passed_cases }}/{{ benchmark.total_cases }}</strong></span>
                  <span>Precision <strong>{{ (benchmark.precision * 100).toFixed(0) }}%</strong></span>
                  <span>Recall <strong>{{ (benchmark.recall * 100).toFixed(0) }}%</strong></span>
                  <span>F1 <strong>{{ (benchmark.f1 * 100).toFixed(0) }}%</strong></span>
                </div>
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>PR mẫu</th>
                      <th>Kỳ vọng</th>
                      <th>Thực tế</th>
                      <th>Trạng thái</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="c in benchmark.cases" :key="c.sample_id">
                      <td>{{ c.title }}</td>
                      <td>{{ c.decision_expected }}</td>
                      <td>{{ c.decision_actual }}</td>
                      <td>
                        <span class="status-text" :class="c.passed ? 'ok' : 'bad'">
                          {{ c.passed ? "Đạt" : "Lệch" }}
                        </span>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            <div class="card-panel">
              <div class="panel-head-row">
                <h3>Lịch sử kiểm tra ({{ history.length }})</h3>
                <button
                  v-if="history.length > 0"
                  type="button"
                  class="danger-link"
                  @click="clearAllHistory"
                >
                  Xóa toàn bộ
                </button>
              </div>

              <p v-if="history.length === 0" class="muted-text">Chưa có báo cáo nào được lưu.</p>

              <ul v-else class="history-stack">
                <li v-for="item in history" :key="item.id">
                  <button type="button" class="history-row" @click="openHistory(item.id)">
                    <strong>{{ item.title }}</strong>
                    <span>{{ item.decision }} · {{ item.score }}/100 · {{ item.findings_count }} phát hiện</span>
                  </button>
                  <button
                    type="button"
                    class="icon-btn"
                    title="Xóa báo cáo này"
                    @click="removeHistory(item.id)"
                  >
                    ×
                  </button>
                </li>
              </ul>
            </div>
          </section>
        </template>
      </main>
    </div>
  </div>
</template>
