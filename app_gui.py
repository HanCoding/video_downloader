"""CustomTkinter 기반 메인 윈도우.

다운로드/정보조회는 백그라운드 스레드에서 실행하고,
스레드는 큐에 결과만 넣고 위젯은 절대 직접 건드리지 않는다.
메인 스레드가 after()로 큐를 주기적으로 비우며 위젯을 갱신한다.
"""

import os
import queue
import threading
import time
import traceback
from tkinter import filedialog, messagebox

import customtkinter

import downloader
import i18n
import licensing
from ffmpeg_setup import get_ffmpeg_path
from utils import human_size, parse_time_to_seconds

_LANG_NAME_TO_CODE = {name: code for code, name in i18n.LANGUAGES.items()}


class VideoDownloaderApp(customtkinter.CTk):
    def __init__(self):
        super().__init__()

        self.geometry("560x560")

        self.ui_queue = queue.Queue()
        self.ffmpeg_path = get_ffmpeg_path()
        self.current_info = None
        self.quality_options = []

        self._build_widgets()
        self._refresh_texts()
        self.after(100, self._poll_queue)

    # ---------- 위젯 구성 ----------

    def _build_widgets(self):
        pad = {"padx": 12, "pady": 6}

        lang_frame = customtkinter.CTkFrame(self, fg_color="transparent")
        lang_frame.pack(fill="x", padx=12, pady=(8, 0))
        self.lang_var = customtkinter.StringVar(value=i18n.LANGUAGES[i18n.get_language()])
        self.lang_menu = customtkinter.CTkOptionMenu(
            lang_frame,
            variable=self.lang_var,
            values=list(i18n.LANGUAGES.values()),
            command=self.on_language_change,
            width=110,
        )
        self.lang_menu.pack(side="right")

        url_frame = customtkinter.CTkFrame(self)
        url_frame.pack(fill="x", **pad)
        self.url_entry = customtkinter.CTkEntry(url_frame)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        self.fetch_button = customtkinter.CTkButton(url_frame, command=self.on_fetch_click)
        self.fetch_button.pack(side="left", padx=(4, 8), pady=8)

        self.status_label = customtkinter.CTkLabel(self, text="", anchor="w")
        self.status_label.pack(fill="x", **pad)

        self.title_label = customtkinter.CTkLabel(self, text="", anchor="w", wraplength=520)
        self.title_label.pack(fill="x", **pad)

        quality_frame = customtkinter.CTkFrame(self)
        quality_frame.pack(fill="x", **pad)
        self.quality_label_widget = customtkinter.CTkLabel(quality_frame, text="")
        self.quality_label_widget.pack(side="left", padx=(8, 4), pady=8)
        self.quality_var = customtkinter.StringVar(value="")
        self.quality_menu = customtkinter.CTkOptionMenu(quality_frame, variable=self.quality_var, values=[""])
        self.quality_menu.pack(side="left", fill="x", expand=True, padx=(4, 8), pady=8)

        self.segment_var = customtkinter.BooleanVar(value=False)
        self.segment_check = customtkinter.CTkCheckBox(
            self, text="", variable=self.segment_var, command=self._toggle_segment_fields
        )
        self.segment_check.pack(anchor="w", **pad)

        self.segment_frame = customtkinter.CTkFrame(self)
        self.segment_start_label_widget = customtkinter.CTkLabel(self.segment_frame, text="")
        self.segment_start_label_widget.pack(side="left", padx=(8, 4), pady=8)
        self.start_entry = customtkinter.CTkEntry(self.segment_frame, width=100)
        self.start_entry.pack(side="left", padx=4, pady=8)
        self.segment_end_label_widget = customtkinter.CTkLabel(self.segment_frame, text="")
        self.segment_end_label_widget.pack(side="left", padx=(12, 4), pady=8)
        self.end_entry = customtkinter.CTkEntry(self.segment_frame, width=100)
        self.end_entry.pack(side="left", padx=4, pady=8)
        # 처음엔 숨김 상태 (체크박스로 표시/숨김 전환)

        dest_frame = customtkinter.CTkFrame(self)
        dest_frame.pack(fill="x", **pad)
        default_dest = os.path.join(os.path.expanduser("~"), "Downloads")
        self.dest_entry = customtkinter.CTkEntry(dest_frame)
        self.dest_entry.insert(0, default_dest)
        self.dest_entry.pack(side="left", fill="x", expand=True, padx=(8, 4), pady=8)
        self.browse_button = customtkinter.CTkButton(dest_frame, command=self.on_browse_click, width=90)
        self.browse_button.pack(side="left", padx=(4, 8), pady=8)

        self.download_button = customtkinter.CTkButton(self, command=self.on_download_click)
        self.download_button.pack(**pad)

        self.progress_bar = customtkinter.CTkProgressBar(self)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", **pad)

        self.progress_label = customtkinter.CTkLabel(self, text="")
        self.progress_label.pack(fill="x", **pad)

    def _toggle_segment_fields(self):
        if self.segment_var.get():
            self.segment_frame.pack(fill="x", padx=12, pady=6, after=self.segment_check)
        else:
            self.segment_frame.pack_forget()

    def on_language_change(self, display_name: str):
        code = _LANG_NAME_TO_CODE.get(display_name)
        if code:
            i18n.set_language(code)
            self._refresh_texts()

    def _refresh_texts(self):
        # 화면에 고정으로 떠 있는 문구만 즉시 다시 그린다. 진행 중인 상태
        # 메시지(예: 다운로드 진행률)는 다음 이벤트가 올 때 새 언어로 표시된다.
        self.title(i18n.t("app_title"))
        self.url_entry.configure(placeholder_text=i18n.t("url_placeholder"))
        self.fetch_button.configure(text=i18n.t("fetch_button"))
        if self.current_info is None:
            self.status_label.configure(text=i18n.t("status_initial"))
        self.quality_label_widget.configure(text=i18n.t("quality_label"))
        if not self.quality_options:
            placeholder = i18n.t("quality_placeholder")
            self.quality_menu.configure(values=[placeholder])
            self.quality_var.set(placeholder)
        self.segment_check.configure(text=i18n.t("segment_checkbox"))
        self.segment_start_label_widget.configure(text=i18n.t("segment_start_label"))
        self.segment_end_label_widget.configure(text=i18n.t("segment_end_label"))
        self.browse_button.configure(text=i18n.t("browse_button"))
        self.download_button.configure(text=i18n.t("download_button"))

    # ---------- 버튼 핸들러 (메인 스레드) ----------

    def on_browse_click(self):
        folder = filedialog.askdirectory(initialdir=self.dest_entry.get() or os.path.expanduser("~"))
        if folder:
            self.dest_entry.delete(0, "end")
            self.dest_entry.insert(0, folder)

    def on_fetch_click(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showerror(i18n.t("error_title"), i18n.t("error_url_required"))
            return

        self.fetch_button.configure(state="disabled", text=i18n.t("fetch_button_loading"))
        self.status_label.configure(text=i18n.t("status_fetching"))
        self.title_label.configure(text="")
        threading.Thread(target=self._fetch_worker, args=(url,), daemon=True).start()

    def on_download_click(self):
        if self.current_info is None:
            messagebox.showerror(i18n.t("error_title"), i18n.t("error_fetch_first"))
            return

        dest = self.dest_entry.get().strip()
        if not dest or not os.path.isdir(dest):
            messagebox.showerror(i18n.t("error_title"), i18n.t("error_invalid_folder"))
            return

        selected_label = self.quality_var.get()
        format_selector = next(
            (o.format_selector for o in self.quality_options if o.label == selected_label), None
        )
        if format_selector is None:
            messagebox.showerror(i18n.t("error_title"), i18n.t("error_select_quality"))
            return

        segment = None
        if self.segment_var.get():
            if not licensing.is_pro_unlocked():
                messagebox.showinfo(i18n.t("pro_feature_title"), i18n.t("pro_feature_message"))
                return
            try:
                start = parse_time_to_seconds(self.start_entry.get())
                end = parse_time_to_seconds(self.end_entry.get())
            except ValueError as e:
                messagebox.showerror(i18n.t("error_title"), str(e))
                return
            if start >= end:
                messagebox.showerror(i18n.t("error_title"), i18n.t("error_start_after_end"))
                return
            duration = self.current_info.get("duration")
            if duration and end > duration:
                messagebox.showerror(i18n.t("error_title"), i18n.t("error_duration_exceeded", duration=duration))
                return
            segment = (start, end)

        if self.ffmpeg_path is None:
            messagebox.showerror(i18n.t("ffmpeg_missing_title"), i18n.t("ffmpeg_missing_message"))
            return

        self.download_button.configure(state="disabled", text=i18n.t("download_button_loading"))
        self.progress_bar.set(0)
        self.progress_label.configure(text="")

        url = self.url_entry.get().strip()
        threading.Thread(
            target=self._download_worker, args=(url, dest, format_selector, segment), daemon=True
        ).start()

    # ---------- 백그라운드 워커 (절대 위젯을 직접 건드리지 않음) ----------

    def _fetch_worker(self, url):
        try:
            info = downloader.fetch_info(url)
            options = downloader.list_quality_options(info)
            self.ui_queue.put(("info_ok", (info, options)))
        except Exception as e:
            traceback.print_exc()
            self.ui_queue.put(("info_err", str(e)))

    def _download_worker(self, url, dest, format_selector, segment):
        def progress_hook(d):
            self.ui_queue.put(("progress", d))

        stop_poll = threading.Event()

        def poll_segment_progress():
            # 구간 다운로드는 ffmpeg가 내부에서 직접 스트림을 받아오므로
            # progress_hooks가 완료 시점에만 호출된다. 대신 폴더에 생성되는
            # 임시 파일 크기를 직접 관찰해 대략적인 진행률을 보여준다.
            start_time = time.time()
            expected_bytes = downloader.estimate_segment_bytes(self.current_info, format_selector, segment)
            while not stop_poll.is_set():
                size = downloader.current_output_size(dest, start_time)
                if expected_bytes:
                    percent = min(0.99, size / expected_bytes) if size else 0.0
                    text = i18n.t(
                        "segment_progress_with_percent",
                        percent=percent * 100,
                        size=human_size(size),
                        expected=human_size(expected_bytes),
                    )
                else:
                    percent = None
                    text = i18n.t("segment_progress_no_percent", size=human_size(size))
                self.ui_queue.put(("segment_progress", (percent, text)))
                stop_poll.wait(0.5)

        try:
            opts = downloader.build_ydl_opts(dest, format_selector, self.ffmpeg_path, segment, progress_hook)
            poll_thread = None
            if segment is not None:
                self.ui_queue.put(("segment_progress_start", None))
                poll_thread = threading.Thread(target=poll_segment_progress, daemon=True)
                poll_thread.start()
            downloader.download(url, opts)
            stop_poll.set()
            self.ui_queue.put(("download_ok", None))
        except Exception as e:
            stop_poll.set()
            traceback.print_exc()
            self.ui_queue.put(("download_err", str(e)))

    # ---------- 큐 소비 (메인 스레드에서만 실행) ----------

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                self._handle_message(kind, payload)
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)

    def _handle_message(self, kind, payload):
        if kind == "info_ok":
            info, options = payload
            self.current_info = info
            self.quality_options = options
            labels = [o.label for o in options]
            self.quality_menu.configure(values=labels)
            self.quality_var.set(labels[0])
            title = info.get("title", "")
            duration = info.get("duration")
            duration_text = i18n.t("duration_suffix", duration=duration) if duration else ""
            self.title_label.configure(text=f"{title}{duration_text}")
            self.status_label.configure(text=i18n.t("status_info_ready"))
            self.fetch_button.configure(state="normal", text=i18n.t("fetch_button"))

        elif kind == "info_err":
            self.status_label.configure(text=i18n.t("status_info_failed"))
            self.fetch_button.configure(state="normal", text=i18n.t("fetch_button"))
            messagebox.showerror(i18n.t("error_generic_title"), payload)

        elif kind == "progress":
            d = payload
            if d.get("status") == "downloading":
                percent_str = d.get("_percent_str", "").strip()
                speed_str = d.get("_speed_str", "").strip()
                self.progress_label.configure(text=f"{percent_str} {speed_str}")
                try:
                    fraction = float(percent_str.rstrip("%")) / 100
                    self.progress_bar.set(max(0.0, min(1.0, fraction)))
                except ValueError:
                    pass
            elif d.get("status") == "finished":
                self.progress_label.configure(text=i18n.t("status_finished_processing"))

        elif kind == "segment_progress_start":
            self.progress_bar.configure(mode="determinate")
            self.progress_bar.set(0)
            self.progress_label.configure(text=i18n.t("status_segment_downloading"))

        elif kind == "segment_progress":
            percent, text = payload
            self.progress_label.configure(text=text)
            if percent is not None:
                self.progress_bar.configure(mode="determinate")
                self.progress_bar.set(percent)
            else:
                self.progress_bar.configure(mode="indeterminate")
                self.progress_bar.start()

        elif kind == "download_ok":
            self.progress_bar.stop()
            self.progress_bar.configure(mode="determinate")
            self.progress_bar.set(1.0)
            self.progress_label.configure(text=i18n.t("status_download_complete"))
            self.download_button.configure(state="normal", text=i18n.t("download_button"))
            messagebox.showinfo(i18n.t("complete_title"), i18n.t("status_download_complete"))

        elif kind == "download_err":
            self.progress_bar.stop()
            self.progress_bar.configure(mode="determinate")
            self.download_button.configure(state="normal", text=i18n.t("download_button"))
            self.progress_label.configure(text=i18n.t("status_download_failed"))
            messagebox.showerror(i18n.t("error_generic_title"), payload)
