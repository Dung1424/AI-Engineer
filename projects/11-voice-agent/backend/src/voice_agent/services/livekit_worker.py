"""Trình điều phối LiveKit WebRTC & Silero VAD thời gian thực cho Mây Voice (Repo 11)."""

import array
import asyncio
import io
import json
import math
import socket
import time
import urllib.parse
import wave
from typing import Dict, List, Optional

from voice_agent.domain.errors import AppError

try:
    from livekit import api as lk_api
    from livekit import rtc
    from livekit.agents import vad as lk_vad
    from livekit.plugins import silero

    LIVEKIT_SDK_AVAILABLE = True
except Exception:
    lk_api = None
    rtc = None
    lk_vad = None
    silero = None
    LIVEKIT_SDK_AVAILABLE = False

OUT_SAMPLE_RATE = 48000  # Chuẩn gốc WebRTC Opus -> không phải resample từng gói, âm thanh mượt
OUT_CHANNELS = 1
FRAME_SAMPLES = OUT_SAMPLE_RATE // 10  # 100ms mỗi gói PCM (4800 mẫu @ 48kHz) giảm giật vòng lặp
STT_SAMPLE_RATE = 16000


def _pcm_frames_to_wav(frames: List[bytes], sample_rate: int = STT_SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"".join(frames))
    return buf.getvalue()


def _pcm_rms(raw: bytes) -> float:
    n = len(raw) // 2
    if n <= 0:
        return 0.0
    samples = array.array("h")
    samples.frombytes(raw[: n * 2])
    # Lấy mẫu bước 2 để nhẹ CPU gấp đôi khi chạy ở 100 frame/giây
    stride = 2 if n >= 64 else 1
    total = 0
    count = 0
    for idx in range(0, n, stride):
        s = samples[idx]
        total += s * s
        count += 1
    return math.sqrt(total / max(1, count))


def _merge_clauses_for_smooth_tts(clauses: List[str], max_chars: int = 175) -> List[str]:
    """Gộp các vế quá ngắn thành cụm tự nhiên (<= 175 ký tự) để giọng đọc liên mạch, không bị ngắt cục."""
    merged: List[str] = []
    buf = ""
    for clause in clauses:
        piece = clause.strip()
        if not piece:
            continue
        candidate = f"{buf} {piece}".strip() if buf else piece
        if len(candidate) <= max_chars:
            buf = candidate
        else:
            if buf:
                merged.append(buf)
            buf = piece
    if buf:
        merged.append(buf)
    return merged


async def _decode_audio_to_pcm48k(audio_bytes: bytes) -> bytes:
    """Giải mã MP3/WAV sang PCM 16-bit mono 48kHz qua ffmpeg để phát trực tiếp mượt lên LiveKit AudioSource."""
    if not audio_bytes:
        return b""
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        "pipe:0",
        "-f",
        "s16le",
        "-acodec",
        "pcm_s16le",
        "-ar",
        str(OUT_SAMPLE_RATE),
        "-ac",
        str(OUT_CHANNELS),
        "pipe:1",
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    pcm, _ = await proc.communicate(input=audio_bytes)
    return pcm if proc.returncode == 0 else b""


class LiveKitVoiceSession:
    """Một phiên AI Agent tham gia trực tiếp phòng LiveKit WebRTC với Silero VAD & Barge-in tức thì."""

    def __init__(self, call_id: str, settings, service, vad_model, on_closed):
        self.call_id = call_id
        self.settings = settings
        self.service = service
        self.vad_model = vad_model
        self.on_closed = on_closed

        self.room = rtc.Room()
        self.audio_source = rtc.AudioSource(OUT_SAMPLE_RATE, OUT_CHANNELS, queue_size_ms=5000)
        self.active_turn_task: Optional[asyncio.Task] = None
        self.audio_stream_tasks: List[asyncio.Task] = []
        self._subscribed_track_sids: set[str] = set()
        self.cancel_event = asyncio.Event()
        self.is_speaking = False
        self.speaking_started_at = 0.0
        self.heard_clauses: List[str] = []
        self.voice_override: Optional[str] = None
        self.auto_vad_enabled = True
        self._manual_recording = False
        self._manual_pcm_chunks: List[bytes] = []
        self._active_vad_stream = None
        self.closed = False
        self._greeted = False

    async def publish_json(self, payload: dict):
        if self.closed:
            return
        try:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            await self.room.local_participant.publish_data(raw, reliable=True)
        except Exception:
            pass

    def _attach_caller_track(self, track, participant):
        if track.kind != rtc.TrackKind.KIND_AUDIO or participant.identity.startswith(
            "may-voice-agent"
        ):
            return
        sid = getattr(track, "sid", None) or id(track)
        if str(sid) in self._subscribed_track_sids:
            return
        self._subscribed_track_sids.add(str(sid))
        print(
            f"[LiveKit] Attached caller audio track sid={sid} from={participant.identity} room={self.call_id}",
            flush=True,
        )
        task = asyncio.create_task(self._consume_caller_audio(track))
        self.audio_stream_tasks.append(task)

    async def start(self):
        token = (
            lk_api.AccessToken(self.settings.livekit_api_key, self.settings.livekit_api_secret)
            .with_identity(f"may-voice-agent-{self.call_id}")
            .with_name("Tổng đài AI Mây Voice")
            .with_grants(
                lk_api.VideoGrants(
                    room_join=True,
                    room=self.call_id,
                    can_publish=True,
                    can_subscribe=True,
                    can_publish_data=True,
                )
            )
            .to_jwt()
        )

        @self.room.on("track_subscribed")
        def _on_track_subscribed(track, _pub, participant):
            self._attach_caller_track(track, participant)

        @self.room.on("participant_connected")
        def _on_participant_connected(participant):
            if not participant.identity.startswith("may-voice-agent") and not self._greeted:
                self._greeted = True
                asyncio.create_task(self._speak_greeting())

        @self.room.on("participant_disconnected")
        def _on_participant_disconnected(participant):
            if participant.identity.startswith("may-voice-agent"):
                return
            asyncio.create_task(self._close_if_room_empty())

        @self.room.on("data_received")
        def _on_data_received(packet):
            if packet.participant and packet.participant.identity.startswith("may-voice-agent"):
                return
            try:
                payload = json.loads(packet.data.decode("utf-8"))
            except Exception:
                return
            asyncio.create_task(self._handle_data_command(payload))

        @self.room.on("disconnected")
        def _on_disconnected():
            asyncio.create_task(self.close())

        await self.room.connect(self.settings.livekit_url, token)
        track = rtc.LocalAudioTrack.create_audio_track("agent-voice", self.audio_source)
        await self.room.local_participant.publish_track(
            track,
            rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE),
        )

        # Kiểm tra nếu khách đã ở sẵn trong phòng (và đã bật track micro trước khi agent vào)
        for p in self.room.remote_participants.values():
            if not p.identity.startswith("may-voice-agent"):
                for pub in p.track_publications.values():
                    if pub.track is not None:
                        self._attach_caller_track(pub.track, p)
                if not self._greeted:
                    self._greeted = True
                    asyncio.create_task(self._speak_greeting())

    async def _close_if_room_empty(self):
        await asyncio.sleep(1.5)
        if self.closed:
            return
        remaining = [
            p
            for p in self.room.remote_participants.values()
            if not p.identity.startswith("may-voice-agent")
        ]
        if not remaining:
            await self.close()

    async def _speak_greeting(self):
        await asyncio.sleep(0.45)
        if self.closed:
            return
        try:
            call = self.service.get_call(self.call_id)
            await self.publish_json(
                {"type": "session_ready", "call": call, "workspace": self.service.workspace()}
            )
            if self.active_turn_task is not None and not self.active_turn_task.done():
                return
            greeting = call["turns"][0]["spoken_text"] if call.get("turns") else ""
            if not greeting:
                return
            self.cancel_event = asyncio.Event()
            self.active_turn_task = asyncio.create_task(
                self._stream_clauses_over_webrtc(
                    [greeting], voice=call["voice"], local_cancel=self.cancel_event
                )
            )
        except Exception:
            pass

    async def cancel_active_turn(self, record_barge_in: bool = True):
        self.cancel_event.set()
        try:
            self.audio_source.clear_queue()
        except Exception:
            pass
        was_running = self.active_turn_task is not None and not self.active_turn_task.done()
        if was_running:
            self.active_turn_task.cancel()
            try:
                await self.active_turn_task
            except (asyncio.CancelledError, Exception):
                pass
        self.active_turn_task = None
        was_speaking = self.is_speaking
        self.is_speaking = False
        if record_barge_in and (was_speaking or was_running):
            heard = " ".join(self.heard_clauses).strip()
            self.service.store.mark_last_assistant_interrupted(self.call_id, heard or None)
            updated = self.service.get_call(self.call_id)
            await self.publish_json(
                {
                    "type": "barge_in_ack",
                    "barge_in_count": updated["barge_in_count"],
                    "call": updated,
                }
            )
            await self.publish_json({"type": "state", "state": "listening"})

    async def _synthesize_pcm(self, clause: str, voice: str) -> bytes:
        audio_bytes, _mime = await self.service.speech.synthesize_clause(clause, voice=voice)
        return await _decode_audio_to_pcm48k(audio_bytes)

    async def _stream_clauses_over_webrtc(
        self,
        clauses: List[str],
        voice: str,
        local_cancel: asyncio.Event,
    ) -> int:
        """Gộp vế mượt, prefetch song song TTS và đẩy PCM 48kHz (100ms/gói) lên track WebRTC LiveKit."""
        smooth_clauses = _merge_clauses_for_smooth_tts(clauses)
        if not smooth_clauses:
            return 0
        self.is_speaking = True
        self.speaking_started_at = time.monotonic()
        self.heard_clauses = []
        tts_first_ms = 0
        await self.publish_json({"type": "state", "state": "speaking"})
        next_task: Optional[asyncio.Task] = None
        try:
            for idx, clause in enumerate(smooth_clauses):
                if local_cancel.is_set() or self.closed:
                    break
                t_clause = time.monotonic()
                if next_task is not None:
                    pcm = await next_task
                    next_task = None
                else:
                    pcm = await self._synthesize_pcm(clause, voice)
                clause_ms = round((time.monotonic() - t_clause) * 1000)
                if idx == 0:
                    tts_first_ms = clause_ms
                    self.speaking_started_at = time.monotonic()
                if local_cancel.is_set() or self.closed or not pcm:
                    break
                if idx + 1 < len(smooth_clauses):
                    next_task = asyncio.create_task(
                        self._synthesize_pcm(smooth_clauses[idx + 1], voice)
                    )
                self.heard_clauses.append(clause)
                bytes_per_frame = FRAME_SAMPLES * 2
                for offset in range(0, len(pcm), bytes_per_frame):
                    if local_cancel.is_set() or self.closed:
                        self.audio_source.clear_queue()
                        return tts_first_ms
                    chunk = pcm[offset : offset + bytes_per_frame]
                    if len(chunk) < bytes_per_frame:
                        chunk = chunk + b"\x00" * (bytes_per_frame - len(chunk))
                    frame = rtc.AudioFrame(
                        data=chunk,
                        sample_rate=OUT_SAMPLE_RATE,
                        num_channels=OUT_CHANNELS,
                        samples_per_channel=FRAME_SAMPLES,
                    )
                    await self.audio_source.capture_frame(frame)
            return tts_first_ms
        finally:
            if next_task is not None and not next_task.done():
                next_task.cancel()
            self.is_speaking = False
            if not local_cancel.is_set() and not self.closed:
                call_now = self.service.get_call(self.call_id)
                st = call_now["status"]
                await self.publish_json(
                    {"type": "state", "state": st if st in ("ended", "transferred") else "idle"}
                )

    async def _process_utterance(
        self,
        user_text: Optional[str],
        wav_bytes: Optional[bytes],
        local_cancel: asyncio.Event,
    ):
        try:
            call_now = self.service.get_call(self.call_id)
            voice = self.voice_override or call_now["voice"]
            stt_ms = 0

            if wav_bytes:
                await self.publish_json({"type": "state", "state": "transcribing"})
                t_stt = time.monotonic()
                user_text = await self.service.speech.transcribe(wav_bytes, language="vi")
                stt_ms = round((time.monotonic() - t_stt) * 1000)
                if local_cancel.is_set():
                    return
                if not user_text:
                    await self.publish_json(
                        {
                            "type": "notice",
                            "message": "Đã nghe thấy âm thanh nhưng chưa rõ lời; bạn thử nói rõ hơn hoặc chọn đúng Micro nhé.",
                        }
                    )
                    await self.publish_json({"type": "state", "state": "idle"})
                    return

            cleaned = (user_text or "").strip()
            if not cleaned:
                await self.publish_json({"type": "state", "state": "idle"})
                return

            await self.publish_json({"type": "user_transcript", "text": cleaned, "stt_ms": stt_ms})
            await self.publish_json({"type": "state", "state": "thinking"})

            user_turn, assistant_turn, clauses, transferred = await self.service.process_text_turn(
                call_id=self.call_id,
                user_text=cleaned,
                stt_ms=stt_ms,
            )
            if local_cancel.is_set():
                return

            await self.publish_json(
                {
                    "type": "assistant_response",
                    "user_turn": user_turn,
                    "assistant_turn": assistant_turn,
                    "transferred": transferred,
                    "total_clauses": len(clauses),
                    "call": self.service.get_call(self.call_id),
                    "workspace": self.service.workspace(),
                }
            )

            tts_first_ms = await self._stream_clauses_over_webrtc(
                clauses, voice=voice, local_cancel=local_cancel
            )
            if local_cancel.is_set():
                return

            llm_ms = assistant_turn["latency"].get("llm_ms", 0)
            total_ms = stt_ms + llm_ms + tts_first_ms
            final_latency = {
                "stt_ms": stt_ms,
                "llm_ms": llm_ms,
                "tts_first_ms": tts_first_ms,
                "total_ms": total_ms,
            }
            self.service.update_turn_latency(self.call_id, assistant_turn["id"], final_latency)
            updated_call = self.service.get_call(self.call_id)
            await self.publish_json(
                {
                    "type": "turn_complete",
                    "turn_id": assistant_turn["id"],
                    "latency": final_latency,
                    "transferred": transferred,
                    "call": updated_call,
                    "workspace": self.service.workspace(),
                }
            )
        except asyncio.CancelledError:
            return
        except AppError as err:
            await self.publish_json({"type": "error", "code": err.code, "message": err.message})
            await self.publish_json({"type": "state", "state": "idle"})
        except Exception as err:
            await self.publish_json(
                {
                    "type": "error",
                    "code": "turn_failed",
                    "message": f"Lỗi xử lý lượt thoại LiveKit: {type(err).__name__}",
                }
            )
            await self.publish_json({"type": "state", "state": "idle"})

    async def _dispatch_wav_utterance(self, wav_bytes: bytes):
        if self.active_turn_task is not None and not self.active_turn_task.done():
            await self.cancel_active_turn(record_barge_in=True)
        self.cancel_event = asyncio.Event()
        self.active_turn_task = asyncio.create_task(
            self._process_utterance(
                user_text=None, wav_bytes=wav_bytes, local_cancel=self.cancel_event
            )
        )

    async def _consume_caller_audio(self, track):
        """Đọc luồng WebRTC 16kHz của khách và chạy Silero VAD thời gian thực (bắt giọng + chống vọng loa)."""
        audio_stream = rtc.AudioStream(track, sample_rate=STT_SAMPLE_RATE, num_channels=1)
        vad_stream = self.vad_model.stream()
        self._active_vad_stream = vad_stream

        async def _pump_frames():
            last_meter_sent = 0.0
            window_max_rms = 0.0
            try:
                async for event in audio_stream:
                    if self.closed:
                        break
                    raw = bytes(event.frame.data)
                    rms = _pcm_rms(raw)
                    if rms > window_max_rms:
                        window_max_rms = rms
                    now_t = time.monotonic()
                    if now_t - last_meter_sent >= 0.35:
                        last_meter_sent = now_t
                        lvl = min(100, int(round(window_max_rms / 40.0)))
                        window_max_rms = 0.0
                        asyncio.create_task(
                            self.publish_json(
                                {"type": "server_mic", "level": lvl, "rms": round(rms, 1)}
                            )
                        )
                    if self._manual_recording:
                        # Giữ tối đa 25 giây PCM 16kHz khi khách dùng chế độ Bấm để nói
                        if len(self._manual_pcm_chunks) < 1250:
                            self._manual_pcm_chunks.append(raw)
                    if self.auto_vad_enabled:
                        vad_stream.push_frame(event.frame)
            except asyncio.CancelledError:
                pass
            except Exception as exc:
                print(f"[LiveKit] _pump_frames error in {self.call_id}: {exc!r}", flush=True)
            finally:
                vad_stream.end_input()

        pump_task = asyncio.create_task(_pump_frames())
        try:
            async for ev in vad_stream:
                if self.closed:
                    break
                if not self.auto_vad_enabled:
                    continue

                if ev.type == lk_vad.VADEventType.START_OF_SPEECH:
                    if self.is_speaking:
                        # Bỏ qua 0.55s đầu mới phát loa & kiểm RMS để tránh loa MacBook tự vọng cắt giọng AI
                        if time.monotonic() - self.speaking_started_at < 0.55:
                            continue
                        speech_rms = _pcm_rms(b"".join(bytes(f.data) for f in ev.frames[-6:]))
                        if speech_rms < 500:
                            continue
                        print(
                            f"[LiveKit] Barge-in triggered in {self.call_id} rms={speech_rms:.0f}",
                            flush=True,
                        )
                        await self.cancel_active_turn(record_barge_in=True)
                    else:
                        await self.publish_json({"type": "state", "state": "listening"})

                elif ev.type == lk_vad.VADEventType.END_OF_SPEECH:
                    frames_bytes = [bytes(f.data) for f in ev.frames]
                    total_bytes = sum(len(b) for b in frames_bytes)
                    if total_bytes < 6400:  # < 0.2s bỏ qua tiếng click/ho ngắn
                        continue
                    rms_val = _pcm_rms(b"".join(frames_bytes))
                    if self.is_speaking and rms_val < 480:
                        continue
                    print(
                        f"[LiveKit] END_OF_SPEECH room={self.call_id} bytes={total_bytes} rms={rms_val:.0f}",
                        flush=True,
                    )
                    wav_bytes = _pcm_frames_to_wav(frames_bytes, STT_SAMPLE_RATE)
                    await self._dispatch_wav_utterance(wav_bytes)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            print(f"[LiveKit] VAD loop error in {self.call_id}: {exc!r}", flush=True)
        finally:
            if self._active_vad_stream is vad_stream:
                self._active_vad_stream = None
            pump_task.cancel()
            try:
                await pump_task
            except (asyncio.CancelledError, Exception):
                pass
            await vad_stream.aclose()
            await audio_stream.aclose()

    async def _handle_data_command(self, payload: dict):
        msg_type = payload.get("type")
        if msg_type == "set_voice" and isinstance(payload.get("voice"), str):
            self.voice_override = payload["voice"]
        elif msg_type == "set_auto_vad":
            self.auto_vad_enabled = bool(payload.get("enabled", True))
        elif msg_type == "ptt_start":
            self.auto_vad_enabled = False
            self._manual_pcm_chunks = []
            self._manual_recording = True
            if self.is_speaking:
                await self.cancel_active_turn(record_barge_in=True)
            else:
                await self.publish_json({"type": "state", "state": "listening"})
        elif msg_type == "ptt_stop":
            self._manual_recording = False
            chunks = self._manual_pcm_chunks
            self._manual_pcm_chunks = []
            if sum(len(c) for c in chunks) >= 4800 and _pcm_rms(b"".join(chunks)) >= 25:
                wav_bytes = _pcm_frames_to_wav(chunks, STT_SAMPLE_RATE)
                await self._dispatch_wav_utterance(wav_bytes)
            else:
                await self.publish_json(
                    {
                        "type": "notice",
                        "message": "Chưa thu được tín hiệu tiếng nói từ Micro — hãy kiểm tra thiết bị Micro đang chọn ở thanh trên nhé.",
                    }
                )
                await self.publish_json({"type": "state", "state": "idle"})
        elif msg_type == "barge_in":
            await self.cancel_active_turn(record_barge_in=True)
        elif msg_type == "text_utterance":
            if isinstance(payload.get("voice"), str):
                self.voice_override = payload["voice"]
            if self.is_speaking or (
                self.active_turn_task is not None and not self.active_turn_task.done()
            ):
                await self.cancel_active_turn(record_barge_in=True)
            self.cancel_event = asyncio.Event()
            self.active_turn_task = asyncio.create_task(
                self._process_utterance(
                    user_text=str(payload.get("text", "")),
                    wav_bytes=None,
                    local_cancel=self.cancel_event,
                )
            )
        elif msg_type == "end_call":
            await self.cancel_active_turn(record_barge_in=False)
            ended = self.service.end_call(self.call_id)
            await self.publish_json(
                {"type": "call_ended", "call": ended, "workspace": self.service.workspace()}
            )
            await self.close()

    async def close(self):
        if self.closed:
            return
        self.closed = True
        self._manual_recording = False
        self._manual_pcm_chunks = []
        await self.cancel_active_turn(record_barge_in=False)
        for task in self.audio_stream_tasks:
            task.cancel()
        self.audio_stream_tasks.clear()
        try:
            await self.room.disconnect()
        except Exception:
            pass
        self.on_closed(self.call_id)


class LiveKitCallManager:
    """Quản lý kết nối LiveKit Server, cấp JWT cho trình duyệt và khởi chạy AI Agent trong từng phòng gọi."""

    def __init__(self, settings, service):
        self.settings = settings
        self.service = service
        self.sessions: Dict[str, LiveKitVoiceSession] = {}
        self._vad_model = None

    def is_available(self) -> bool:
        if not LIVEKIT_SDK_AVAILABLE or not self.settings.livekit_url:
            return False
        parsed = urllib.parse.urlparse(self.settings.livekit_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "wss" else 7880)
        try:
            with socket.create_connection((host, port), timeout=0.35):
                return True
        except OSError:
            return False

    def _get_vad(self):
        if self._vad_model is None:
            self._vad_model = silero.VAD.load(
                min_speech_duration=0.08,
                min_silence_duration=0.45,
                prefix_padding_duration=0.30,
                max_buffered_speech=15.0,
                activation_threshold=0.35,
            )
        return self._vad_model

    def create_caller_token(self, call_id: str, caller_name: str) -> dict:
        if not LIVEKIT_SDK_AVAILABLE:
            raise AppError("livekit_missing", "Chưa cài livekit Python SDK.", 503)
        token = (
            lk_api.AccessToken(self.settings.livekit_api_key, self.settings.livekit_api_secret)
            .with_identity(f"caller-{call_id}")
            .with_name(caller_name or "Khách hàng")
            .with_grants(
                lk_api.VideoGrants(
                    room_join=True,
                    room=call_id,
                    can_publish=True,
                    can_subscribe=True,
                    can_publish_data=True,
                )
            )
            .to_jwt()
        )
        return {
            "url": self.settings.livekit_url,
            "room": call_id,
            "token": token,
        }

    async def ensure_agent_joined(self, call_id: str):
        if not self.is_available():
            raise AppError(
                "livekit_unavailable",
                "LiveKit Server chưa chạy trên cổng 7880; ứng dụng sẽ tự chạy bằng WebSocket dự phòng.",
                503,
            )
        # Đóng sạch các phiên phòng cũ còn tồn đọng trong local-workspace để không ăn CPU nền
        for old_id in list(self.sessions.keys()):
            if old_id != call_id:
                await self.close_session(old_id)
        if call_id in self.sessions and not self.sessions[call_id].closed:
            return
        # Tải Silero VAD trên threadpool để không bao giờ khóa event loop FastAPI
        vad_model = await asyncio.to_thread(self._get_vad)
        session = LiveKitVoiceSession(
            call_id=call_id,
            settings=self.settings,
            service=self.service,
            vad_model=vad_model,
            on_closed=lambda cid: self.sessions.pop(cid, None),
        )
        self.sessions[call_id] = session
        await session.start()

    async def close_session(self, call_id: str):
        session = self.sessions.pop(call_id, None)
        if session:
            await session.close()

    async def close_all(self):
        for cid in list(self.sessions.keys()):
            await self.close_session(cid)
