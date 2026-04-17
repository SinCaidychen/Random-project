#!/usr/bin/env python3
"""
Korean → Vietnamese Real-time Translator
-----------------------------------------
- Thu âm từ microphone bằng sounddevice
- Nhận dạng tiếng Hàn bằng faster-whisper (chạy local, CPU)
- Dịch sang tiếng Việt bằng Google Translate (qua deep-translator, miễn phí)
- Hiển thị kết quả bằng Tkinter, cập nhật mỗi câu hoặc mỗi 5 giây
"""

import tkinter as tk
from tkinter import font as tkfont
import threading
import queue
import time
import sys

import numpy as np

# ──────────────────────────────────────────────────────────────────────────────
# Cấu hình
# ──────────────────────────────────────────────────────────────────────────────
SAMPLE_RATE     = 16000   # Hz — Whisper yêu cầu 16 kHz
BLOCK_SEC       = 0.5     # đọc audio mỗi 0.5 giây
BLOCK_SIZE      = int(SAMPLE_RATE * BLOCK_SEC)
MAX_BUFFER_SEC  = 5.0     # buộc xử lý sau tối đa 5 giây
SILENCE_THRESH  = 0.008   # ngưỡng RMS coi là im lặng
SILENCE_SEC     = 0.8     # im lặng ≥ 0.8 giây → xử lý ngay
MIN_SPEECH_SEC  = 0.6     # bỏ qua đoạn âm thanh quá ngắn
WHISPER_MODEL   = "base"  # tiny | base | small  (base ~145 MB, cân bằng tốc độ/độ chính xác)

# ──────────────────────────────────────────────────────────────────────────────
# Kiểm tra thư viện
# ──────────────────────────────────────────────────────────────────────────────
def check_imports():
    missing = []
    for pkg in ("sounddevice", "faster_whisper", "deep_translator"):
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        print("Thiếu thư viện:", ", ".join(missing))
        print("Hãy chạy: pip install -r requirements.txt")
        sys.exit(1)

check_imports()

import sounddevice as sd
from faster_whisper import WhisperModel
from deep_translator import GoogleTranslator

# ──────────────────────────────────────────────────────────────────────────────
# Logic xử lý âm thanh
# ──────────────────────────────────────────────────────────────────────────────
class AudioProcessor:
    """
    Luồng xử lý ba tầng tách biệt nhau:
      1. audio_callback  → ghi chunk vào queue (không bao giờ bị block)
      2. accumulator     → tích lũy buffer, quyết định khi nào gửi đi xử lý
      3. transcribe_task → chạy Whisper + dịch trong thread riêng
    Dùng threading.Event (is_processing) để đảm bảo không chạy 2 batch song song,
    tránh CPU quá tải và kết quả lẫn lộn.
    """

    def __init__(self, on_result, on_status):
        self.on_result  = on_result   # callback(ko_text, vi_text)
        self.on_status  = on_status   # callback(message_str)
        self.audio_q    = queue.Queue()
        self.is_processing = threading.Event()
        self._running   = False

        self.on_status("Đang tải Whisper model, vui lòng đợi...")
        self.model      = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
        self.translator = GoogleTranslator(source="ko", target="vi")
        self.on_status("Sẵn sàng! Hãy nói tiếng Hàn vào microphone...")

    # ── Khởi động / dừng ──────────────────────────────────────────────────────
    def start(self):
        self._running = True
        threading.Thread(target=self._accumulator, daemon=True).start()
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            blocksize=BLOCK_SIZE,
            callback=self._audio_callback,
        )
        self._stream.start()

    def stop(self):
        self._running = False
        if hasattr(self, "_stream"):
            self._stream.stop()
            self._stream.close()

    # ── Tầng 1: thu âm (chạy trong callback của sounddevice) ──────────────────
    def _audio_callback(self, indata, frames, time_info, status):
        # Chỉ lấy channel 0; copy để tránh ghi đè buffer nội bộ của sounddevice
        self.audio_q.put(indata[:, 0].copy())

    # ── Tầng 2: tích lũy và quyết định thời điểm xử lý ───────────────────────
    def _accumulator(self):
        buffer        = []   # list[np.ndarray] — các chunk chưa xử lý
        silence_blks  = 0    # số block liên tiếp dưới ngưỡng im lặng

        while self._running:
            try:
                chunk = self.audio_q.get(timeout=1.0)
            except queue.Empty:
                continue

            buffer.append(chunk)
            rms      = float(np.sqrt(np.mean(chunk ** 2)))
            buf_sec  = len(buffer) * BLOCK_SEC

            if rms < SILENCE_THRESH:
                silence_blks += 1
            else:
                silence_blks = 0

            silence_elapsed = silence_blks * BLOCK_SEC

            # Xử lý khi: hết 5 giây  HOẶC  im lặng đủ lâu sau khi có giọng nói
            should_process = (
                buf_sec >= MAX_BUFFER_SEC
                or (silence_elapsed >= SILENCE_SEC and buf_sec >= MIN_SPEECH_SEC)
            )

            if should_process and not self.is_processing.is_set():
                audio_np = np.concatenate(buffer).flatten()
                buffer        = []
                silence_blks  = 0

                # Bỏ qua nếu toàn bộ là im lặng
                if float(np.sqrt(np.mean(audio_np ** 2))) < SILENCE_THRESH * 0.5:
                    continue

                self.is_processing.set()
                self.on_status("Đang nhận dạng...")
                threading.Thread(
                    target=self._transcribe_and_translate,
                    args=(audio_np,),
                    daemon=True,
                ).start()

    # ── Tầng 3: nhận dạng giọng nói + dịch ───────────────────────────────────
    def _transcribe_and_translate(self, audio_np: np.ndarray):
        try:
            # Whisper nhận numpy float32 16 kHz trực tiếp — không cần ffmpeg
            segments, _ = self.model.transcribe(
                audio_np,
                language="ko",
                beam_size=1,         # beam=1 = greedy, nhanh nhất
                best_of=1,
                vad_filter=True,     # bộ lọc VAD nội bộ của Whisper
                vad_parameters={"min_silence_duration_ms": 400},
            )
            ko_text = " ".join(seg.text for seg in segments).strip()

            if not ko_text:
                self.on_status("Sẵn sàng! Hãy nói tiếng Hàn vào microphone...")
                return

            self.on_status("Đang dịch...")
            vi_text = self.translator.translate(ko_text) or "(không dịch được)"
            self.on_result(ko_text, vi_text)
            self.on_status(f"Cập nhật lúc {time.strftime('%H:%M:%S')} — đang lắng nghe...")

        except Exception as exc:
            self.on_status(f"Lỗi: {exc}")
        finally:
            self.is_processing.clear()


# ──────────────────────────────────────────────────────────────────────────────
# Giao diện Tkinter
# ──────────────────────────────────────────────────────────────────────────────
class App:
    BG_ROOT  = "#1a1a2e"
    BG_KO    = "#16213e"
    BG_VI    = "#0f3460"
    RED      = "#e94560"
    BLUE     = "#53d8fb"
    WHITE    = "#f0f0f0"
    GREY     = "#888888"

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Phiên dịch Hàn → Việt  |  한국어 → 베트남어")
        self.root.geometry("880x340")
        self.root.configure(bg=self.BG_ROOT)
        self.root.resizable(True, False)
        self._build_ui()

        # Khởi tạo processor sau khi UI đã sẵn sàng (model tải trong __init__)
        self.processor = AudioProcessor(
            on_result=self._update_labels,
            on_status=self._set_status,
        )
        self.processor.start()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Xây dựng UI ───────────────────────────────────────────────────────────
    def _build_ui(self):
        LABEL_FONT  = ("Segoe UI", 10, "bold")
        KOREAN_FONT = ("Malgun Gothic", 16)
        VIET_FONT   = ("Segoe UI", 16)
        STATUS_FONT = ("Segoe UI", 9)

        def section(bg, tag, tag_color, text_font):
            frm = tk.Frame(self.root, bg=bg, padx=14, pady=8)
            frm.pack(fill="x", padx=18, pady=(14, 2))
            tk.Label(frm, text=tag, font=LABEL_FONT, bg=bg, fg=tag_color).pack(anchor="w")
            lbl = tk.Label(
                frm, text="...",
                font=text_font, bg=bg, fg=self.WHITE,
                wraplength=830, justify="left", anchor="w",
            )
            lbl.pack(fill="x", pady=(4, 2))
            return lbl

        self.ko_lbl = section(self.BG_KO, "한국어  (Tiếng Hàn)", self.RED,  KOREAN_FONT)
        self.vi_lbl = section(self.BG_VI, "Tiếng Việt",          self.BLUE, VIET_FONT)

        self._status_var = tk.StringVar(value="Đang khởi động...")
        tk.Label(
            self.root, textvariable=self._status_var,
            bg=self.BG_ROOT, fg=self.GREY, font=STATUS_FONT,
        ).pack(pady=8)

    # ── Callbacks an toàn với thread (dùng root.after) ────────────────────────
    def _update_labels(self, ko: str, vi: str):
        self.root.after(0, self.ko_lbl.config, {"text": ko})
        self.root.after(0, self.vi_lbl.config, {"text": vi})

    def _set_status(self, msg: str):
        self.root.after(0, self._status_var.set, msg)

    # ── Vòng lặp chính ────────────────────────────────────────────────────────
    def run(self):
        self.root.mainloop()

    def _on_close(self):
        self.processor.stop()
        self.root.destroy()


# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = App()
    app.run()
