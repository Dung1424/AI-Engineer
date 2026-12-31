import { Room, RoomEvent, Track } from "livekit-client";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { api } from "../services/api";
import type {
  LatencyMetrics,
  ProviderStatus,
  SessionState,
  VoiceCallDetail,
  VoiceId,
  VoiceMode,
  WorkspaceData,
} from "../types";

interface QueuedAudio {
  text: string;
  audioBase64: string;
  mimeType: string;
}

function withTimeout<T>(promise: Promise<T>, ms: number, message: string): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const timer = window.setTimeout(() => reject(new Error(message)), ms);
    promise.then(
      (val) => {
        window.clearTimeout(timer);
        resolve(val);
      },
      (err) => {
        window.clearTimeout(timer);
        reject(err);
      },
    );
  });
}

function pickRecorderMimeType(): string {
  if (typeof MediaRecorder === "undefined" || typeof MediaRecorder.isTypeSupported !== "function") {
    return "";
  }
  for (const candidate of [
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/mp4",
    "audio/ogg;codecs=opus",
  ]) {
    if (MediaRecorder.isTypeSupported(candidate)) return candidate;
  }
  return "";
}

export function useVoiceSession() {
  const provider = ref<ProviderStatus | null>(null);
  const workspace = ref<WorkspaceData | null>(null);
  const activeCall = ref<VoiceCallDetail | null>(null);

  const selectedMode = ref<VoiceMode>("cloudflare");
  const selectedVoice = ref<VoiceId>("vi-VN-HoaiMyNeural");
  const preferredTransport = ref<"livekit" | "websocket">("websocket");
  const callerName = ref("Khách hàng");
  const autoVad = ref(false);
  const muteSpeaker = ref(false);

  const sessionState = ref<SessionState>("idle");
  const transportMode = ref<"livekit" | "websocket" | "none">("none");
  const wsConnected = ref(false);
  const micActive = ref(false);
  const isRecording = ref(false);
  const micLevel = ref(0);
  const serverMicLevel = ref(0);
  const audioInputs = ref<{ deviceId: string; label: string }[]>([]);
  const selectedMicId = ref("");
  const testingMic = ref(false);
  const liveTranscriptPreview = ref("");
  const lastLatency = ref<LatencyMetrics | null>(null);
  const bannerNotice = ref("");
  const errorMessage = ref("");
  const busy = ref(false);

  // LiveKit WebRTC state
  let lkRoom: Room | null = null;
  let lkAudioElements: HTMLAudioElement[] = [];

  // Fallback WebSocket & Web Audio playback state
  let socket: WebSocket | null = null;
  let audioQueue: QueuedAudio[] = [];
  let isPlayingAudio = false;
  let playbackGen = 0;
  let currentPlaybackTurnId: number | null = null;
  let previewAbort: AbortController | null = null;
  let playbackCtx: AudioContext | null = null;
  let currentSource: AudioBufferSourceNode | null = null;
  let currentAudioEl: HTMLAudioElement | null = null;
  let heardClauses: string[] = [];

  // Browser Adaptive RMS VAD state (throttled interval — tránh bão re-render 60fps gây đơ web)
  let mediaStream: MediaStream | null = null;
  let audioContext: AudioContext | null = null;
  let analyser: AnalyserNode | null = null;
  let vadTimer: number | null = null;
  let vadTimeData: Uint8Array<ArrayBuffer> | null = null;
  let noiseFloor = 0.012;
  let lastMeterUpdateAt = 0;
  let recorder: MediaRecorder | null = null;
  let recordedChunks: Blob[] = [];
  let vadSpeaking = false;
  let silenceStartedAt = 0;
  let recordingStartedAt = 0;

  const callActive = computed(
    () => Boolean(activeCall.value && activeCall.value.status === "active"),
  );

  watch(muteSpeaker, (muted) => {
    for (const el of lkAudioElements) {
      el.muted = muted;
    }
    if (muted) {
      stopPlaybackImmediately();
    }
  });

  watch(selectedVoice, (voice) => {
    if (lkRoom && transportMode.value === "livekit") {
      void sendLiveKitData({ type: "set_voice", voice });
    }
  });

  function clearMessages() {
    errorMessage.value = "";
    bannerNotice.value = "";
  }

  function unlockAudioOutput() {
    if (typeof window === "undefined") return;
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;
    if (!playbackCtx || playbackCtx.state === "closed") {
      playbackCtx = new AudioCtx();
    }
    if (playbackCtx.state === "suspended") {
      void playbackCtx.resume();
    }
    try {
      const buf = playbackCtx.createBuffer(1, 1, 22050);
      const src = playbackCtx.createBufferSource();
      src.buffer = buf;
      src.connect(playbackCtx.destination);
      src.start(0);
    } catch {
      // ignore
    }
  }

  async function loadInitial() {
    busy.value = true;
    clearMessages();
    try {
      const [prov, ws] = await Promise.all([api.provider(), api.workspace()]);
      provider.value = prov;
      workspace.value = ws;
      if (!prov.cloudflare_available) {
        selectedMode.value = "demo";
      }
      // Mặc định dùng WebSocket (ổn định nhất trên Chrome/Cốc Cốc/Safari, tránh lỗi loopback ICE WebRTC)
      // Người dùng vẫn có thể chọn LiveKit WebRTC ngay trên thanh điều khiển khi cần thử nghiệm WebRTC.
      preferredTransport.value = "websocket";
      autoVad.value = false;
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không tải được dữ liệu.";
    } finally {
      busy.value = false;
    }
  }

  function stopPlaybackImmediately(): string {
    playbackGen += 1;
    const heard = heardClauses.join(" ").trim();
    audioQueue = [];
    isPlayingAudio = false;
    if (previewAbort) {
      previewAbort.abort();
      previewAbort = null;
    }
    if (currentSource) {
      try {
        currentSource.onended = null;
        currentSource.stop();
        currentSource.disconnect();
      } catch {
        // ignore
      }
      currentSource = null;
    }
    if (currentAudioEl) {
      try {
        currentAudioEl.pause();
        currentAudioEl.src = "";
      } catch {
        // ignore
      }
      currentAudioEl = null;
    }
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    return heard;
  }

  function base64ToArrayBuffer(b64: string): ArrayBuffer {
    const binary = atob(b64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    return bytes.buffer;
  }

  async function playArrayBuffer(
    arrayBuf: ArrayBuffer,
    mimeType: string,
    gen: number,
  ): Promise<void> {
    if (muteSpeaker.value || gen !== playbackGen) return;
    if (playbackCtx) {
      try {
        if (playbackCtx.state === "suspended") {
          await playbackCtx.resume();
        }
        if (gen !== playbackGen) return;
        const decoded = await playbackCtx.decodeAudioData(arrayBuf.slice(0));
        if (gen !== playbackGen || !playbackCtx) return;
        if (currentSource) {
          try {
            currentSource.onended = null;
            currentSource.stop();
            currentSource.disconnect();
          } catch {
            // ignore
          }
          currentSource = null;
        }
        await new Promise<void>((resolve) => {
          if (!playbackCtx || gen !== playbackGen) {
            resolve();
            return;
          }
          const src = playbackCtx.createBufferSource();
          src.buffer = decoded;
          src.connect(playbackCtx.destination);
          currentSource = src;
          src.onended = () => {
            if (currentSource === src) currentSource = null;
            resolve();
          };
          src.start(0);
        });
        return;
      } catch {
        if (gen !== playbackGen) return;
      }
    }
    if (gen !== playbackGen) return;
    const blob = new Blob([arrayBuf], { type: mimeType || "audio/mpeg" });
    const url = URL.createObjectURL(blob);
    await new Promise<void>((resolve) => {
      if (gen !== playbackGen) {
        URL.revokeObjectURL(url);
        resolve();
        return;
      }
      const audio = new Audio(url);
      currentAudioEl = audio;
      const cleanup = () => {
        if (currentAudioEl === audio) currentAudioEl = null;
        URL.revokeObjectURL(url);
        resolve();
      };
      audio.onended = cleanup;
      audio.onerror = cleanup;
      audio.play().catch(cleanup);
    });
  }

  function speakFallbackBrowser(text: string): Promise<void> {
    return new Promise((resolve) => {
      if (
        muteSpeaker.value ||
        typeof window === "undefined" ||
        !("speechSynthesis" in window)
      ) {
        resolve();
        return;
      }
      const utter = new SpeechSynthesisUtterance(text);
      utter.lang = "vi-VN";
      utter.rate = 1.08;
      utter.onend = () => resolve();
      utter.onerror = () => resolve();
      window.speechSynthesis.speak(utter);
    });
  }

  async function drainAudioQueue() {
    if (isPlayingAudio) return;
    const gen = playbackGen;
    isPlayingAudio = true;
    try {
      while (audioQueue.length > 0 && gen === playbackGen) {
        const next = audioQueue.shift()!;
        heardClauses.push(next.text);
        if (muteSpeaker.value) continue;
        if (next.audioBase64) {
          const buf = base64ToArrayBuffer(next.audioBase64);
          await playArrayBuffer(buf, next.mimeType, gen);
        } else if (gen === playbackGen) {
          await speakFallbackBrowser(next.text);
        }
      }
    } finally {
      if (gen === playbackGen) {
        isPlayingAudio = false;
        if (sessionState.value === "speaking" && callActive.value) {
          sessionState.value = micActive.value && autoVad.value ? "listening" : "idle";
        }
      }
    }
  }

  async function speakTextViaPreview(text: string) {
    unlockAudioOutput();
    if (muteSpeaker.value || !text.trim()) return;
    stopPlaybackImmediately();
    const gen = playbackGen;
    const controller = new AbortController();
    previewAbort = controller;
    sessionState.value = "speaking";
    try {
      const resp = await fetch(
        `/api/tts/preview?voice=${encodeURIComponent(selectedVoice.value)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: text.slice(0, 750) }),
          signal: controller.signal,
        },
      );
      if (gen !== playbackGen) return;
      if (resp.ok) {
        const mime = resp.headers.get("content-type") || "audio/mpeg";
        const buf = await resp.arrayBuffer();
        if (gen !== playbackGen) return;
        if (buf.byteLength > 200) {
          await playArrayBuffer(buf, mime, gen);
        } else {
          await speakFallbackBrowser(text);
        }
      } else {
        await speakFallbackBrowser(text);
      }
    } catch {
      if (gen !== playbackGen) return;
      await speakFallbackBrowser(text);
    } finally {
      if (previewAbort === controller) previewAbort = null;
      if (gen === playbackGen && sessionState.value === "speaking") {
        sessionState.value =
          callActive.value && micActive.value && autoVad.value ? "listening" : "idle";
      }
    }
  }

  function handleIncomingEvent(msg: Record<string, unknown>) {
    const t = msg.type;
    if (t === "session_ready") {
      activeCall.value = msg.call as VoiceCallDetail;
      workspace.value = msg.workspace as WorkspaceData;
    } else if (t === "state") {
      sessionState.value = msg.state as SessionState;
    } else if (t === "user_transcript") {
      liveTranscriptPreview.value = String(msg.text ?? "");
    } else if (t === "assistant_response") {
      if (transportMode.value !== "livekit") {
        stopPlaybackImmediately();
      }
      const turn = msg.assistant_turn as { id?: number };
      currentPlaybackTurnId = turn?.id ?? null;
      heardClauses = [];
      liveTranscriptPreview.value = "";
      if (msg.call) {
        activeCall.value = msg.call as VoiceCallDetail;
      } else if (activeCall.value) {
        activeCall.value = {
          ...activeCall.value,
          turns: [
            ...activeCall.value.turns,
            msg.user_turn as VoiceCallDetail["turns"][number],
            msg.assistant_turn as VoiceCallDetail["turns"][number],
          ],
        };
      }
      if (msg.workspace) {
        workspace.value = msg.workspace as WorkspaceData;
      }
    } else if (t === "audio_chunk") {
      if (currentPlaybackTurnId !== null && msg.turn_id !== currentPlaybackTurnId) {
        return;
      }
      audioQueue.push({
        text: String(msg.text ?? ""),
        audioBase64: String(msg.audio_base64 ?? ""),
        mimeType: String(msg.mime_type ?? "audio/mpeg"),
      });
      void drainAudioQueue();
    } else if (t === "turn_complete") {
      lastLatency.value = msg.latency as LatencyMetrics;
      activeCall.value = msg.call as VoiceCallDetail;
      workspace.value = msg.workspace as WorkspaceData;
    } else if (t === "barge_in_ack") {
      liveTranscriptPreview.value = "";
      activeCall.value = msg.call as VoiceCallDetail;
      bannerNotice.value = `Đã ngắt lời tức thì (Tổng ${msg.barge_in_count} lần trong cuộc gọi).`;
    } else if (t === "call_ended") {
      liveTranscriptPreview.value = "";
      stopPlaybackImmediately();
      stopMicrophone();
      activeCall.value = msg.call as VoiceCallDetail;
      workspace.value = msg.workspace as WorkspaceData;
      sessionState.value = (msg.call as VoiceCallDetail).status === "active"
        ? "idle"
        : ((msg.call as VoiceCallDetail).status as SessionState);
    } else if (t === "server_mic") {
      const lvl = Number(msg.level ?? 0);
      serverMicLevel.value = lvl;
      if (transportMode.value === "livekit" && Math.abs(lvl - micLevel.value) >= 2) {
        micLevel.value = lvl;
      }
    } else if (t === "notice") {
      bannerNotice.value = String(msg.message ?? "");
    } else if (t === "error") {
      errorMessage.value = String(msg.message ?? "");
    }
  }

  async function sendLiveKitData(payload: Record<string, unknown>) {
    if (!lkRoom) return;
    const raw = new TextEncoder().encode(JSON.stringify(payload));
    await lkRoom.localParticipant.publishData(raw, { reliable: true });
  }

  async function refreshAudioInputs() {
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.enumerateDevices) return;
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const mics = devices
        .filter((d) => d.kind === "audioinput")
        .map((d, idx) => ({
          deviceId: d.deviceId,
          label: d.label || `Micro ${idx + 1}`,
        }));
      audioInputs.value = mics;
      if (!selectedMicId.value && mics.length > 0) {
        const builtIn = mics.find((m) => /macbook|built-in|internal|default/i.test(m.label));
        selectedMicId.value = (builtIn || mics[0]!).deviceId;
      }
    } catch {
      // ignore
    }
  }

  function stopLiveKitMicMeter() {
    micLevel.value = 0;
    serverMicLevel.value = 0;
  }

  async function testMicrophone() {
    if (testingMic.value) return;
    clearMessages();
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      errorMessage.value = "Trình duyệt không hỗ trợ truy cập Micro.";
      return;
    }
    testingMic.value = true;
    bannerNotice.value = "Đang kiểm tra Micro trong 2.5 giây — bạn hãy nói thử 'Alo 1 2 3' nhé…";
    let testStream: MediaStream | null = null;
    let testCtx: AudioContext | null = null;
    try {
      testStream = await withTimeout(
        navigator.mediaDevices.getUserMedia({
          audio: selectedMicId.value
            ? { deviceId: { ideal: selectedMicId.value }, echoCancellation: false }
            : { echoCancellation: false },
        }),
        8000,
        "Hết thời gian chờ cấp quyền Micro trên trình duyệt.",
      );
      await refreshAudioInputs();
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      testCtx = new AudioCtx();
      await testCtx.resume();
      const src = testCtx.createMediaStreamSource(testStream);
      const node = testCtx.createAnalyser();
      node.fftSize = 256;
      const silentGain = testCtx.createGain();
      silentGain.gain.value = 0;
      src.connect(node);
      node.connect(silentGain);
      silentGain.connect(testCtx.destination);

      const data = new Uint8Array(node.fftSize);
      let peak = 0;
      const track = testStream.getAudioTracks()[0];
      const trackLabel = track?.label || "Micro mặc định";
      const trackMuted = Boolean(track?.muted);
      const deadline = performance.now() + 2500;
      while (performance.now() < deadline) {
        node.getByteTimeDomainData(data);
        let sum = 0;
        for (let i = 0; i < data.length; i++) {
          const v = (data[i]! - 128) / 128;
          sum += v * v;
        }
        const rms = Math.sqrt(sum / data.length);
        if (rms > peak) peak = rms;
        micLevel.value = Math.min(100, Math.round(rms * 420));
        await new Promise((r) => setTimeout(r, 120));
      }
      const peakPct = Math.min(100, Math.round(peak * 420));
      if (peakPct >= 3) {
        bannerNotice.value = `Micro "${trackLabel}" đang thu tốt (đỉnh ${peakPct}%). Bạn có thể bấm Bắt đầu cuộc gọi rồi bấm "Bấm để nói (Mic)"!`;
      } else {
        errorMessage.value =
          `Micro "${trackLabel}" chỉ nhận được ${peakPct}%${trackMuted ? " (đang bị hệ thống tắt tiếng)" : ""}. ` +
          "Hãy kiểm tra quyền Micro của trình duyệt trong System Settings → Privacy & Security → Microphone, hoặc biểu tượng ổ khóa/Micro trên thanh địa chỉ rồi tải lại trang.";
      }
    } catch (err) {
      errorMessage.value =
        err instanceof Error
          ? `Không mở được Micro: ${err.message}`
          : "Trình duyệt từ chối quyền Micro.";
    } finally {
      testingMic.value = false;
      if (testCtx) void testCtx.close().catch(() => {});
      if (testStream) {
        for (const t of testStream.getTracks()) t.stop();
      }
      if (!micActive.value) micLevel.value = 0;
    }
  }

  async function selectMicrophone(deviceId: string) {
    selectedMicId.value = deviceId;
    if (lkRoom && transportMode.value === "livekit") {
      try {
        await lkRoom.switchActiveDevice("audioinput", deviceId);
        bannerNotice.value = "Đã chuyển sang thiết bị Micro mới.";
      } catch {
        errorMessage.value = "Không chuyển được thiết bị Micro này.";
      }
    } else if (transportMode.value === "websocket" && micActive.value) {
      stopMicrophone();
      await enableMicrophone();
      bannerNotice.value = "Đã chuyển sang thiết bị Micro mới (WebSocket).";
    }
  }

  function disconnectLiveKit() {
    stopLiveKitMicMeter();
    for (const el of lkAudioElements) {
      try {
        el.pause();
        el.remove();
      } catch {
        // ignore
      }
    }
    lkAudioElements = [];
    if (lkRoom) {
      try {
        void lkRoom.disconnect();
      } catch {
        // ignore
      }
      lkRoom = null;
    }
    if (transportMode.value === "livekit") {
      transportMode.value = "none";
      wsConnected.value = false;
      micActive.value = false;
      isRecording.value = false;
      micLevel.value = 0;
    }
  }

  async function connectLiveKitRoom(callId: string) {
    disconnectLiveKit();
    disconnectSocket();
    const creds = await api.livekitToken(callId);
    const room = new Room({
      adaptiveStream: false,
      dynacast: false,
      audioCaptureDefaults: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
    });
    lkRoom = room;

    room.on(RoomEvent.TrackSubscribed, (track) => {
      if (lkRoom !== room) return;
      if (track.kind === Track.Kind.Audio) {
        const el = track.attach() as HTMLAudioElement;
        el.autoplay = true;
        el.muted = muteSpeaker.value;
        el.style.display = "none";
        document.body.appendChild(el);
        lkAudioElements.push(el);
        void el.play().catch(() => {
          bannerNotice.value = "Trình duyệt cần bạn bấm 1 nút bất kỳ để bật âm thanh WebRTC.";
        });
      }
    });

    room.on(RoomEvent.TrackUnsubscribed, (track) => {
      for (const el of track.detach()) {
        el.remove();
      }
    });

    room.on(RoomEvent.DataReceived, (payload) => {
      if (lkRoom !== room) return;
      try {
        const msg = JSON.parse(new TextDecoder().decode(payload));
        handleIncomingEvent(msg);
      } catch {
        // ignore
      }
    });

    room.on(RoomEvent.Disconnected, () => {
      if (lkRoom === room) {
        stopLiveKitMicMeter();
        wsConnected.value = false;
        micActive.value = false;
        isRecording.value = false;
        micLevel.value = 0;
      }
    });

    await withTimeout(
      room.connect(creds.url, creds.token),
      5500,
      "LiveKit WebRTC quá thời gian kết nối (5.5s).",
    );
    transportMode.value = "livekit";
    wsConnected.value = true;
    await sendLiveKitData({ type: "set_auto_vad", enabled: autoVad.value });
    bannerNotice.value =
      "Đã kết nối phòng LiveKit WebRTC + Silero VAD (khử vọng âm chuẩn tổng đài).";

    if (autoVad.value) {
      await enableLiveKitMic();
    }
  }

  async function enableLiveKitMic() {
    if (!lkRoom) return;
    try {
      await withTimeout(
        lkRoom.localParticipant.setMicrophoneEnabled(true, {
          deviceId: selectedMicId.value ? { ideal: selectedMicId.value } : undefined,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        }),
        5000,
        "Hết thời gian chờ bật Micro WebRTC.",
      );
      micActive.value = true;
      isRecording.value = autoVad.value;
      await refreshAudioInputs();
      sessionState.value = "listening";
    } catch {
      micActive.value = false;
      isRecording.value = false;
      bannerNotice.value =
        "Chưa bật được Micro WebRTC — hãy thử chuyển Kênh truyền sang WebSocket (ổn định) hoặc kiểm tra quyền Micro.";
    }
  }

  async function disableLiveKitMic() {
    stopLiveKitMicMeter();
    if (!lkRoom) return;
    try {
      await lkRoom.localParticipant.setMicrophoneEnabled(false);
    } catch {
      // ignore
    }
    micActive.value = false;
    isRecording.value = false;
    micLevel.value = 0;
  }

  function connectSocket(callId: string): Promise<void> {
    disconnectSocket();
    disconnectLiveKit();
    return new Promise<void>((resolve, reject) => {
      const ws = new WebSocket(api.wsUrl(callId));
      socket = ws;
      let settled = false;
      const timer = window.setTimeout(() => {
        if (!settled) {
          settled = true;
          reject(new Error("Kết nối WebSocket quá thời gian."));
        }
      }, 4500);

      ws.onopen = () => {
        transportMode.value = "websocket";
        wsConnected.value = true;
        if (!settled) {
          settled = true;
          window.clearTimeout(timer);
          resolve();
        }
      };

      ws.onclose = () => {
        if (socket === ws) {
          socket = null;
          wsConnected.value = false;
          transportMode.value = "none";
        }
        if (!settled) {
          settled = true;
          window.clearTimeout(timer);
          reject(new Error("WebSocket đóng sớm."));
        }
      };

      ws.onerror = () => {
        errorMessage.value = "Kết nối WebSocket bị gián đoạn; hãy bắt đầu lại cuộc gọi.";
      };

      ws.onmessage = (event) => {
        if (socket !== ws) return;
        handleIncomingEvent(JSON.parse(event.data));
      };
    });
  }

  function disconnectSocket() {
    if (socket) {
      try {
        socket.close();
      } catch {
        // ignore
      }
      socket = null;
    }
    if (transportMode.value === "websocket") {
      wsConnected.value = false;
      transportMode.value = "none";
    }
  }

  async function startNewCall() {
    unlockAudioOutput();
    clearMessages();
    liveTranscriptPreview.value = "";
    lastLatency.value = null;
    stopPlaybackImmediately();
    stopMicrophone();
    disconnectLiveKit();
    disconnectSocket();
    busy.value = true;
    try {
      const res = await api.startCall({
        caller_name: callerName.value.trim() || "Khách hàng",
        mode: selectedMode.value,
        voice: selectedVoice.value,
      });
      activeCall.value = res.call;
      workspace.value = res.workspace;
      lastLatency.value = null;
      sessionState.value = "idle";

      if (preferredTransport.value === "livekit" && provider.value?.livekit_available) {
        try {
          await connectLiveKitRoom(res.call.id);
          return;
        } catch {
          disconnectLiveKit();
          bannerNotice.value = "LiveKit WebRTC không phản hồi kịp; đã tự chuyển sang WebSocket ổn định.";
        }
      }

      await connectSocket(res.call.id);
      if (autoVad.value) {
        await enableMicrophone();
      } else {
        bannerNotice.value =
          "Đã kết nối tổng đài (WebSocket). Bấm 'Bấm để nói (Mic)' để nói rồi bấm lại để gửi, hoặc bật 'Rảnh tay (Auto-VAD)'.";
      }
      const greeting = res.call.turns?.[0]?.spoken_text || res.call.turns?.[0]?.text;
      if (greeting && !muteSpeaker.value) {
        void speakTextViaPreview(greeting);
      }
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không thể bắt đầu cuộc gọi.";
    } finally {
      busy.value = false;
    }
  }

  function triggerBargeIn() {
    currentPlaybackTurnId = null;
    const heard = stopPlaybackImmediately();
    if (transportMode.value === "livekit" && lkRoom) {
      void sendLiveKitData({ type: "barge_in", heard_text: heard });
    } else if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ type: "barge_in", heard_text: heard }));
    }
    sessionState.value = "listening";
  }

  function sendTextUtterance(text: string) {
    unlockAudioOutput();
    const cleaned = text.trim();
    if (!cleaned) return;
    if (transportMode.value === "livekit" && lkRoom) {
      clearMessages();
      // Phản hồi UI tức thì (<16ms) thay vì đợi 2-4 giây LLM rồi mới hiện tin nhắn
      liveTranscriptPreview.value = cleaned;
      sessionState.value = "thinking";
      void sendLiveKitData({
        type: "text_utterance",
        text: cleaned,
        voice: selectedVoice.value,
      });
      return;
    }
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      errorMessage.value = "Hãy bấm Bắt đầu cuộc gọi trước khi gửi câu thoại.";
      return;
    }
    clearMessages();
    const wasSpeaking =
      isPlayingAudio || currentSource !== null || sessionState.value === "speaking";
    liveTranscriptPreview.value = cleaned;
    sessionState.value = "thinking";
    currentPlaybackTurnId = null;
    const heard = stopPlaybackImmediately();
    if (wasSpeaking) {
      socket.send(JSON.stringify({ type: "barge_in", heard_text: heard }));
    }
    socket.send(
      JSON.stringify({
        type: "text_utterance",
        text: cleaned,
        voice: selectedVoice.value,
        heard_text: heard,
      }),
    );
  }

  async function blobToBase64(blob: Blob): Promise<string> {
    const buffer = await blob.arrayBuffer();
    const bytes = new Uint8Array(buffer);
    let binary = "";
    const step = 0x8000;
    for (let i = 0; i < bytes.length; i += step) {
      binary += String.fromCharCode(...bytes.subarray(i, i + step));
    }
    return btoa(binary);
  }

  function beginRecorderSegment() {
    if (!mediaStream || isRecording.value) return;
    if (isPlayingAudio || sessionState.value === "speaking") {
      triggerBargeIn();
    }
    recordedChunks = [];
    const mime = pickRecorderMimeType();
    try {
      recorder = mime
        ? new MediaRecorder(mediaStream, { mimeType: mime })
        : new MediaRecorder(mediaStream);
    } catch (err) {
      vadSpeaking = false;
      isRecording.value = false;
      errorMessage.value =
        err instanceof Error
          ? `Trình duyệt không hỗ trợ ghi âm MediaRecorder: ${err.message}`
          : "Không khởi tạo được bộ ghi âm trình duyệt.";
      return;
    }
    const activeMime = recorder.mimeType || mime || "audio/webm";
    recorder.ondataavailable = (ev) => {
      if (ev.data && ev.data.size > 0) recordedChunks.push(ev.data);
    };
    recorder.onstop = async () => {
      const chunks = recordedChunks;
      recordedChunks = [];
      isRecording.value = false;
      vadSpeaking = false;
      silenceStartedAt = 0;
      if (!chunks.length || !socket || socket.readyState !== WebSocket.OPEN) return;
      const blob = new Blob(chunks, { type: activeMime });
      if (blob.size < 400) {
        bannerNotice.value = "Đoạn thu âm quá ngắn; bạn thử nói rõ hơn trong 1–2 giây nhé.";
        sessionState.value = "idle";
        return;
      }
      sessionState.value = "transcribing";
      const b64 = await blobToBase64(blob);
      socket.send(
        JSON.stringify({
          type: "audio_utterance",
          audio_base64: b64,
          mime_type: activeMime,
          voice: selectedVoice.value,
        }),
      );
    };
    recordingStartedAt = performance.now();
    isRecording.value = true;
    sessionState.value = "listening";
    recorder.start(250);
  }

  function finishRecorderSegment() {
    if (recorder && recorder.state !== "inactive") {
      try {
        recorder.stop();
      } catch {
        isRecording.value = false;
        vadSpeaking = false;
      }
    }
  }

  function tickVadMeter() {
    if (!analyser || !micActive.value || !vadTimeData) return;
    analyser.getByteTimeDomainData(vadTimeData);
    let sum = 0;
    for (let i = 0; i < vadTimeData.length; i++) {
      const v = (vadTimeData[i]! - 128) / 128;
      sum += v * v;
    }
    const rms = Math.sqrt(sum / vadTimeData.length);
    const nowMs = performance.now();

    // Chỉ cập nhật UI ~8 lần/giây khi mức mic đổi rõ rệt để tuyệt đối không làm đơ web
    if (nowMs - lastMeterUpdateAt >= 120) {
      lastMeterUpdateAt = nowMs;
      const nextPct = Math.min(100, Math.round(rms * 320));
      if (Math.abs(nextPct - micLevel.value) >= 2) {
        micLevel.value = nextPct;
      }
    }

    // Hiệu chỉnh nền tiếng ồn động (Adaptive Noise Floor) khi không nói và không phát loa
    if (!vadSpeaking && !isPlayingAudio) {
      noiseFloor = Math.min(0.05, Math.max(0.006, noiseFloor * 0.92 + rms * 0.08));
    }

    if (
      autoVad.value &&
      callActive.value &&
      sessionState.value !== "transcribing" &&
      sessionState.value !== "thinking"
    ) {
      const speechThreshold = isPlayingAudio
        ? Math.max(0.085, noiseFloor * 4.5)
        : Math.max(0.025, noiseFloor * 2.4);

      if (rms > speechThreshold) {
        silenceStartedAt = 0;
        if (!vadSpeaking && !isRecording.value) {
          vadSpeaking = true;
          beginRecorderSegment();
        }
      } else if (vadSpeaking) {
        if (!silenceStartedAt) {
          silenceStartedAt = nowMs;
        } else if (nowMs - silenceStartedAt > 850 && nowMs - recordingStartedAt > 450) {
          vadSpeaking = false;
          silenceStartedAt = 0;
          finishRecorderSegment();
        }
      }

      // Chặn kẹt ghi âm vô tận khi phòng ồn: tự động cắt & gửi sau tối đa 10 giây
      if (vadSpeaking && isRecording.value && nowMs - recordingStartedAt > 10000) {
        vadSpeaking = false;
        silenceStartedAt = 0;
        finishRecorderSegment();
      }
    }
  }

  async function enableMicrophone() {
    clearMessages();
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      errorMessage.value =
        "Trình duyệt chưa hỗ trợ thu âm Micro; hãy dùng ô nhập thoại hoặc kịch bản mẫu.";
      return;
    }
    try {
      mediaStream = await withTimeout(
        navigator.mediaDevices.getUserMedia({
          audio: {
            deviceId: selectedMicId.value ? { ideal: selectedMicId.value } : undefined,
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
        }),
        8000,
        "Hết thời gian chờ quyền Micro trên trình duyệt.",
      );
      await refreshAudioInputs();
      const AudioCtx =
        window.AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      audioContext = new AudioCtx();
      await audioContext.resume();
      const source = audioContext.createMediaStreamSource(mediaStream);
      analyser = audioContext.createAnalyser();
      analyser.fftSize = 256;
      vadTimeData = new Uint8Array(new ArrayBuffer(analyser.fftSize));
      noiseFloor = 0.012;
      const silentGain = audioContext.createGain();
      silentGain.gain.value = 0;
      source.connect(analyser);
      analyser.connect(silentGain);
      silentGain.connect(audioContext.destination);
      micActive.value = true;
      if (vadTimer !== null) window.clearInterval(vadTimer);
      vadTimer = window.setInterval(tickVadMeter, 80);
    } catch (err) {
      errorMessage.value =
        err instanceof Error
          ? `Không mở được Micro: ${err.message}. Kiểm tra quyền Micro của trình duyệt rồi thử lại.`
          : "Chưa cấp quyền Micro. Bạn vẫn có thể gọi bằng 4 nút kịch bản mẫu hoặc nhập thoại.";
    }
  }

  function stopMicrophone() {
    if (transportMode.value === "livekit" && lkRoom) {
      void disableLiveKitMic();
    }
    vadSpeaking = false;
    silenceStartedAt = 0;
    if (vadTimer !== null) {
      window.clearInterval(vadTimer);
      vadTimer = null;
    }
    vadTimeData = null;
    finishRecorderSegment();
    if (audioContext) {
      void audioContext.close().catch(() => {});
      audioContext = null;
    }
    analyser = null;
    if (mediaStream) {
      for (const track of mediaStream.getTracks()) track.stop();
      mediaStream = null;
    }
    micActive.value = false;
    isRecording.value = false;
    micLevel.value = 0;
  }

  async function togglePushToTalk() {
    unlockAudioOutput();
    if (!callActive.value) {
      await startNewCall();
    }
    if (transportMode.value === "livekit" && lkRoom) {
      if (autoVad.value) {
        if (micActive.value) {
          await disableLiveKitMic();
        } else {
          await enableLiveKitMic();
        }
      } else {
        if (!isRecording.value) {
          if (!micActive.value) {
            await enableLiveKitMic();
          }
          if (micActive.value) {
            isRecording.value = true;
            await sendLiveKitData({ type: "ptt_start" });
          }
        } else {
          isRecording.value = false;
          await sendLiveKitData({ type: "ptt_stop" });
        }
      }
      return;
    }
    if (!micActive.value) {
      await enableMicrophone();
    }
    if (!micActive.value) return;
    if (isRecording.value) {
      finishRecorderSegment();
    } else {
      beginRecorderSegment();
    }
  }

  async function toggleAutoVad() {
    autoVad.value = !autoVad.value;
    if (transportMode.value === "livekit" && lkRoom) {
      await sendLiveKitData({ type: "set_auto_vad", enabled: autoVad.value });
      if (autoVad.value) {
        await enableLiveKitMic();
      } else {
        isRecording.value = false;
      }
      return;
    }
    if (autoVad.value && callActive.value && !micActive.value) {
      await enableMicrophone();
    }
  }

  async function endActiveCall() {
    if (!activeCall.value) return;
    const callId = activeCall.value.id;
    // Cập nhật giao diện cúp máy tức thì (<16ms) rồi mới chốt ở backend
    liveTranscriptPreview.value = "";
    sessionState.value = "ended";
    activeCall.value = { ...activeCall.value, status: "ended" };
    stopPlaybackImmediately();
    stopMicrophone();
    disconnectLiveKit();
    disconnectSocket();
    try {
      const res = await api.endCall(callId);
      activeCall.value = res.call;
      workspace.value = res.workspace;
      sessionState.value = res.call.status === "active" ? "idle" : res.call.status;
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không thể kết thúc cuộc gọi.";
    }
  }

  async function selectHistoryCall(callId: string) {
    clearMessages();
    liveTranscriptPreview.value = "";
    stopPlaybackImmediately();
    stopMicrophone();
    disconnectLiveKit();
    disconnectSocket();
    try {
      const detail = await api.getCall(callId);
      activeCall.value = detail;
      sessionState.value = detail.status === "active" ? "idle" : detail.status;
      if (detail.status === "active") {
        if (preferredTransport.value === "livekit" && provider.value?.livekit_available) {
          try {
            await connectLiveKitRoom(detail.id);
          } catch {
            disconnectLiveKit();
            await connectSocket(detail.id);
          }
        } else {
          await connectSocket(detail.id);
        }
      }
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không tải được cuộc gọi.";
    }
  }

  async function resetAll() {
    clearMessages();
    liveTranscriptPreview.value = "";
    stopPlaybackImmediately();
    stopMicrophone();
    disconnectLiveKit();
    disconnectSocket();
    busy.value = true;
    try {
      workspace.value = await api.resetWorkspace();
      activeCall.value = null;
      lastLatency.value = null;
      sessionState.value = "idle";
      bannerNotice.value = "Đã đặt lại dữ liệu đơn hàng, lịch hẹn và lịch sử cuộc gọi.";
    } catch (err) {
      errorMessage.value = err instanceof Error ? err.message : "Không đặt lại được workspace.";
    } finally {
      busy.value = false;
    }
  }

  onBeforeUnmount(() => {
    stopPlaybackImmediately();
    if (playbackCtx) {
      void playbackCtx.close();
      playbackCtx = null;
    }
    stopMicrophone();
    disconnectLiveKit();
    disconnectSocket();
  });

  return {
    provider,
    workspace,
    activeCall,
    selectedMode,
    selectedVoice,
    preferredTransport,
    callerName,
    autoVad,
    muteSpeaker,
    sessionState,
    transportMode,
    wsConnected,
    micActive,
    isRecording,
    micLevel,
    serverMicLevel,
    audioInputs,
    selectedMicId,
    testingMic,
    liveTranscriptPreview,
    lastLatency,
    bannerNotice,
    errorMessage,
    busy,
    callActive,
    loadInitial,
    startNewCall,
    selectMicrophone,
    testMicrophone,
    triggerBargeIn,
    sendTextUtterance,
    speakTextViaPreview,
    togglePushToTalk,
    toggleAutoVad,
    endActiveCall,
    selectHistoryCall,
    resetAll,
  };
}
