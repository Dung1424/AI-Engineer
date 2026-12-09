import io
import json
import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from call_notes.domain.errors import AppError

MAX_SECONDS = 180
MAX_BYTES = 15 * 1024 * 1024
FORMATS = {"wav", "mp3", "mov", "flac", "ogg", "matroska", "aac"}


def normalize_audio(data, settings):
    if not data or len(data) > MAX_BYTES:
        raise AppError("audio_too_large", "Nhận bản ghi có dữ liệu, tối đa 15 MiB.", 413)
    if not shutil.which(settings.ffmpeg_path) or not shutil.which(settings.ffprobe_path):
        raise AppError("ffmpeg_missing", "Cần cài FFmpeg và ffprobe để đọc âm thanh.", 503)
    with tempfile.TemporaryDirectory(prefix="call-audio-") as directory:
        source, target = Path(directory) / "input", Path(directory) / "audio.wav"
        source.write_bytes(data)
        try:
            probe = subprocess.run(
                [
                    settings.ffprobe_path,
                    "-v",
                    "error",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-format_whitelist",
                    ",".join(sorted(FORMATS)),
                    "-show_format",
                    "-show_streams",
                    "-of",
                    "json",
                    str(source),
                ],
                capture_output=True,
                timeout=10,
                check=True,
            )
            metadata = json.loads(probe.stdout)
            streams = [
                stream
                for stream in metadata.get("streams", [])
                if stream.get("codec_type") == "audio"
            ]
            if not streams or len(streams) != 1 or streams[0].get("channels", 0) not in {1, 2}:
                raise AppError(
                    "unsupported_audio", "Nhận một track âm thanh mono hoặc stereo.", 422
                )
            if any(
                stream.get("codec_type") == "video"
                and not stream.get("disposition", {}).get("attached_pic")
                for stream in metadata["streams"]
            ):
                raise AppError("video_not_supported", "Chỉ nhận bản ghi âm, chưa nhận video.", 415)
            duration = float(
                metadata.get("format", {}).get("duration", streams[0].get("duration", 0))
            )
            if not math.isfinite(duration) or duration > MAX_SECONDS + 0.1:
                raise AppError("audio_too_long", "Bản local nhận tối đa 3 phút mỗi bản ghi.", 413)
            subprocess.run(
                [
                    settings.ffmpeg_path,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-nostdin",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-format_whitelist",
                    ",".join(sorted(FORMATS)),
                    "-i",
                    str(source),
                    "-map",
                    "0:a:0",
                    "-vn",
                    "-sn",
                    "-dn",
                    "-t",
                    str(MAX_SECONDS + 1),
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-c:a",
                    "pcm_s16le",
                    "-map_metadata",
                    "-1",
                    str(target),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
                check=True,
            )
            canonical = target.read_bytes()
            with wave.open(io.BytesIO(canonical), "rb") as audio:
                duration = audio.getnframes() / audio.getframerate()
                if (
                    audio.getnchannels() != 1
                    or audio.getsampwidth() != 2
                    or audio.getframerate() != 16000
                ):
                    raise ValueError("Sai định dạng chuẩn hóa.")
            if not 0.2 <= duration <= MAX_SECONDS:
                raise AppError(
                    "invalid_duration",
                    "Bản ghi cần từ 0,2 giây đến 3 phút, không tự cắt phần dư.",
                    413,
                )
            return canonical, round(duration, 4)
        except AppError:
            raise
        except subprocess.TimeoutExpired as error:
            raise AppError("audio_timeout", "Đọc âm thanh quá thời gian cho phép.", 504) from error
        except (ValueError, OSError, subprocess.CalledProcessError, wave.Error) as error:
            raise AppError(
                "invalid_audio", "Không đọc được âm thanh hoặc định dạng chưa hỗ trợ.", 422
            ) from error


def audio_response(data, range_header):
    """Hỗ trợ một byte range để trình duyệt tua WAV; không phục vụ đường dẫn tùy ý."""
    import re

    from fastapi.responses import Response

    size = len(data)
    headers = {"Accept-Ranges": "bytes"}
    if not range_header:
        return Response(data, media_type="audio/wav", headers=headers)
    match = re.fullmatch(r"bytes=(\d{0,20})-(\d{0,20})", range_header)
    if not match or not any(match.groups()):
        return Response(status_code=416, headers={**headers, "Content-Range": f"bytes */{size}"})
    first, last = match.groups()
    if first:
        start, end = int(first), min(int(last) if last else size - 1, size - 1)
    else:
        start, end = max(0, size - int(last)), size - 1
    if start >= size or start > end:
        return Response(status_code=416, headers={**headers, "Content-Range": f"bytes */{size}"})
    return Response(
        data[start : end + 1],
        status_code=206,
        media_type="audio/wav",
        headers={**headers, "Content-Range": f"bytes {start}-{end}/{size}"},
    )
