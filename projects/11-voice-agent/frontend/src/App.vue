<script setup lang="ts">
import { onMounted, ref } from "vue";
import SideRecordsPanel from "./components/SideRecordsPanel.vue";
import TranscriptPanel from "./components/TranscriptPanel.vue";
import VoiceOrb from "./components/VoiceOrb.vue";
import { useVoiceSession } from "./composables/useVoiceSession";
import { api } from "./services/api";

const session = useVoiceSession();
const typedInput = ref("");
const showStatusPopover = ref(false);

onMounted(() => {
  void session.loadInitial();
});

async function handleSendText() {
  const val = typedInput.value.trim();
  if (!val) return;
  if (!session.callActive.value) {
    await session.startNewCall();
    // Đợi nhẹ WebSocket mở
    await new Promise((r) => setTimeout(r, 250));
  }
  session.sendTextUtterance(val);
  typedInput.value = "";
}

async function handleQuickScenario(text: string) {
  if (!session.callActive.value) {
    await session.startNewCall();
    await new Promise((r) => setTimeout(r, 250));
  }
  session.sendTextUtterance(text);
}
</script>

<template>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <span class="brand-dot" />
        <div>
          <h1>Mây Voice</h1>
          <p>Tổng đài AI đàm thoại 2 chiều · LiveKit WebRTC, Silero VAD &amp; Ngắt lời tức thì</p>
        </div>
      </div>

      <div class="top-actions">
        <div class="status-anchor">
          <button
            type="button"
            class="status-pill"
            :class="session.provider.value?.cloudflare_available ? 'ready' : 'offline'"
            @click="showStatusPopover = !showStatusPopover"
          >
            <span class="dot" />
            {{
              session.provider.value?.livekit_available && session.provider.value?.cloudflare_available
                ? "LiveKit WebRTC · Silero VAD · Llama 3.3 70B"
                : session.provider.value?.cloudflare_available
                  ? "Cloudflare AI · Whisper + Llama 3.3 70B"
                  : "Chế độ Offline mẫu"
            }}
          </button>

          <div v-if="showStatusPopover && session.provider.value" class="popover">
            <div class="pop-row">
              <span>Đường truyền:</span>
              <strong>
                {{
                  session.provider.value.livekit_available
                    ? "LiveKit WebRTC (7880)"
                    : "WebSocket dự phòng"
                }}
              </strong>
            </div>
            <div class="pop-row">
              <span>Bắt giọng (VAD):</span>
              <code>{{ session.provider.value.vad_engine || "Silero VAD" }}</code>
            </div>
            <div class="pop-row">
              <span>STT (Nghe):</span>
              <code>{{ session.provider.value.asr_model }}</code>
            </div>
            <div class="pop-row">
              <span>LLM + NLU:</span>
              <code>{{ session.provider.value.llm_model }}</code>
            </div>
            <div class="pop-row">
              <span>TTS (Nói):</span>
              <code>{{ session.provider.value.tts_engine }}</code>
            </div>
            <div class="pop-row">
              <span>Công cụ cho phép:</span>
              <strong>{{ session.provider.value.tools_count }} tools an toàn</strong>
            </div>
            <div class="pop-row">
              <span>Trạng thái phòng:</span>
              <strong>
                {{
                  session.wsConnected.value
                    ? session.transportMode.value === "livekit"
                      ? "Đang nối LiveKit WebRTC"
                      : "Đang nối WebSocket"
                    : "Chưa mở"
                }}
              </strong>
            </div>
          </div>
        </div>

        <button type="button" class="btn-ghost" :disabled="session.busy.value" @click="session.resetAll">
          Đặt lại
        </button>
      </div>
    </header>

    <main class="workspace-grid">
      <section class="call-stage">
        <div class="controls-bar">
          <div class="control-group">
            <label>
              Chế độ AI
              <select v-model="session.selectedMode.value" :disabled="session.callActive.value">
                <option value="cloudflare" :disabled="!session.provider.value?.cloudflare_available">
                  Cloudflare AI thật
                </option>
                <option value="demo">Luồng mẫu offline</option>
              </select>
            </label>

            <label>
              Giọng tổng đài
              <select v-model="session.selectedVoice.value">
                <option
                  v-for="v in session.workspace.value?.voices ?? []"
                  :key="v.id"
                  :value="v.id"
                >
                  {{ v.label }}
                </option>
              </select>
            </label>

            <label>
              Kênh truyền
              <select v-model="session.preferredTransport.value" :disabled="session.callActive.value">
                <option value="livekit" :disabled="!session.provider.value?.livekit_available">
                  LiveKit WebRTC
                </option>
                <option value="websocket">WebSocket (ổn định)</option>
              </select>
            </label>

            <label v-if="session.audioInputs.value.length > 0">
              Micro ({{ session.micLevel.value }}%)
              <select
                :value="session.selectedMicId.value"
                @change="session.selectMicrophone(($event.target as HTMLSelectElement).value)"
              >
                <option
                  v-for="m in session.audioInputs.value"
                  :key="m.deviceId"
                  :value="m.deviceId"
                >
                  {{ m.label }}
                </option>
              </select>
            </label>

            <label class="toggle-inline">
              <input
                type="checkbox"
                :checked="session.autoVad.value"
                @change="session.toggleAutoVad"
              />
              <span>Rảnh tay (Auto-VAD)</span>
            </label>

            <label class="toggle-inline">
              <input v-model="session.muteSpeaker.value" type="checkbox" />
              <span>Tắt loa</span>
            </label>

            <button
              type="button"
              class="btn-mini-speaker"
              :disabled="session.testingMic.value"
              @click="session.testMicrophone"
            >
              {{ session.testingMic.value ? "🎙️ Đang đo Mic…" : `🎙️ Thử Mic (${session.micLevel.value}%)` }}
            </button>

            <button
              type="button"
              class="btn-mini-speaker"
              @click="session.speakTextViaPreview('Dạ tổng đài AI Mây Voice xin chào anh chị, loa đang hoạt động bình thường ạ.')"
            >
              🔊 Thử loa
            </button>
          </div>

          <div class="call-buttons">
            <button
              v-if="!session.callActive.value"
              type="button"
              class="btn-primary"
              :disabled="session.busy.value"
              @click="session.startNewCall"
            >
              Bắt đầu cuộc gọi
            </button>
            <template v-else>
              <button
                type="button"
                class="btn-talk"
                :class="{ recording: session.isRecording.value }"
                @click="session.togglePushToTalk"
              >
                {{
                  session.transportMode.value === "livekit" && session.autoVad.value
                    ? session.micActive.value
                      ? "Tắt Micro (WebRTC)"
                      : "Bật Micro (WebRTC)"
                    : session.isRecording.value
                      ? "Dừng & Gửi giọng"
                      : "Bấm để nói (Mic)"
                }}
              </button>
              <button
                v-if="session.sessionState.value === 'speaking'"
                type="button"
                class="btn-warn"
                @click="session.triggerBargeIn"
              >
                Ngắt lời (Barge-in)
              </button>
              <button type="button" class="btn-danger" @click="session.endActiveCall">
                Cúp máy
              </button>
            </template>
          </div>
        </div>

        <div class="stage-status-strip">
          <VoiceOrb
            :state="session.sessionState.value"
            :mic-level="session.micLevel.value"
            :call-active="session.callActive.value"
            :is-recording="session.isRecording.value"
          />
          <div v-if="session.lastLatency.value" class="latency-badge-box">
            <span class="lat-title">Độ trễ lượt gần nhất</span>
            <div class="lat-metrics">
              <span>STT <b>{{ session.lastLatency.value.stt_ms ?? 0 }}ms</b></span>
              <span>LLM <b>{{ session.lastLatency.value.llm_ms ?? 0 }}ms</b></span>
              <span>TTS đầu <b>{{ session.lastLatency.value.tts_first_ms ?? 0 }}ms</b></span>
              <span>Tổng <b>{{ session.lastLatency.value.total_ms ?? 0 }}ms</b></span>
            </div>
          </div>
          <a
            v-else-if="session.activeCall.value"
            class="link-export"
            :href="api.exportMarkdownUrl(session.activeCall.value.id)"
            target="_blank"
            rel="noopener"
          >
            Xuất biên bản (.md)
          </a>
        </div>

        <div v-if="session.errorMessage.value" class="alert error">
          {{ session.errorMessage.value }}
        </div>
        <div v-else-if="session.bannerNotice.value" class="alert notice">
          {{ session.bannerNotice.value }}
        </div>

        <TranscriptPanel
          :turns="session.activeCall.value?.turns ?? []"
          :live-transcript-preview="session.liveTranscriptPreview.value"
          @replay="session.speakTextViaPreview"
        />

        <div class="composer-area">
          <div
            v-if="session.callActive.value && session.activeCall.value?.dialog_state?.pending_confirmation"
            class="confirm-bar"
          >
            <span>
              AI đang chờ bạn xác nhận bằng lời để
              <strong>
                {{
                  session.activeCall.value.dialog_state.pending_confirmation === "booking"
                    ? "lưu lịch hẹn kỹ thuật"
                    : "tạo phiếu yêu cầu hoàn tiền"
                }}
              </strong>:
            </span>
            <div class="confirm-actions">
              <button
                type="button"
                class="btn-confirm-yes"
                @click="session.sendTextUtterance('Đúng rồi em, xác nhận làm giúp anh nhé.')"
              >
                ✓ Đúng rồi, xác nhận
              </button>
              <button
                type="button"
                class="btn-confirm-no"
                @click="session.sendTextUtterance('Khoan đã, hủy bước này để chỉnh lại thông tin.')"
              >
                ✗ Hủy / Sửa lại
              </button>
            </div>
          </div>

          <div class="scenarios-row">
            <span class="scenarios-label">Thử nhanh 1 chạm:</span>
            <button
              v-for="sc in session.workspace.value?.quick_scenarios ?? []"
              :key="sc.id"
              type="button"
              class="scenario-chip"
              :disabled="session.busy.value || session.sessionState.value === 'thinking' || session.sessionState.value === 'transcribing'"
              @click="handleQuickScenario(sc.text)"
            >
              {{ sc.label }}
            </button>
          </div>

          <form class="text-form" @submit.prevent="handleSendText">
            <input
              v-model="typedInput"
              type="text"
              placeholder="Hoặc gõ câu thoại nhanh vào đây (AI vẫn trả lời bằng giọng nói)…"
            />
            <button
              type="submit"
              class="btn-send"
              :disabled="session.busy.value || session.sessionState.value === 'thinking' || session.sessionState.value === 'transcribing'"
            >
              {{ session.sessionState.value === "thinking" ? "Đang xử lý…" : "Gửi thoại" }}
            </button>
          </form>
        </div>
      </section>

      <SideRecordsPanel
        :workspace="session.workspace.value"
        :active-call="session.activeCall.value"
        @select-call="session.selectHistoryCall"
      />
    </main>
  </div>
</template>
