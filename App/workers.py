"""Background QThread workers for yt-dlp probing, downloading, and maintenance."""
from __future__ import annotations

import json
import os
from pathlib import Path
import queue
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request

from PySide6.QtCore import QThread, Signal

from command_builder import (
    APP_ROOT,
    build_command,
    build_probe_command,
    detect_js_runtime,
    extract_destination_path,
    format_bytes,
    format_eta,
    parse_progress_line,
    resolve_ffmpeg_executable,
    resolve_ytdlp_executable,
)
from options_model import DownloadOptions

_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _utf8_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    bin_dir = APP_ROOT / "bin"
    if bin_dir.is_dir():
        cur_path = env.get("PATH", "")
        env["PATH"] = f"{bin_dir}{os.pathsep}{cur_path}" if cur_path else str(bin_dir)
    return env


def kill_process_tree(pid: int | None) -> None:
    if not pid:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=_NO_WINDOW,
                timeout=5,
            )
    except Exception:
        pass


class ToolCheckWorker(QThread):
    checked = Signal(dict)

    def __init__(self, ytdlp_override: str = "", ffmpeg_override: str = "", parent=None):
        super().__init__(parent)
        self.ytdlp_override = ytdlp_override
        self.ffmpeg_override = ffmpeg_override

    def run(self):
        ytdlp = resolve_ytdlp_executable(self.ytdlp_override)
        ytdlp_version = ""
        if ytdlp:
            try:
                res = subprocess.run(
                    [ytdlp, "--version"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=_utf8_env(),
                    creationflags=_NO_WINDOW,
                    timeout=8,
                )
                if res.returncode == 0:
                    ytdlp_version = res.stdout.strip().splitlines()[0]
            except Exception:
                ytdlp_version = ""

        ffmpeg = resolve_ffmpeg_executable(self.ffmpeg_override)
        js_name, js_path = detect_js_runtime()
        self.checked.emit({
            "ytdlp_path": ytdlp,
            "ytdlp_version": ytdlp_version,
            "ffmpeg_path": ffmpeg,
            "js_runtime": js_name,
            "js_runtime_path": js_path,
        })


def _oembed_endpoint(url: str) -> str | None:
    try:
        host = urllib.parse.urlsplit(url.strip()).netloc.lower()
    except Exception:
        return None
    if host.startswith(("www.", "m.")):
        host = host.split(".", 1)[1]
    encoded = urllib.parse.quote(url.strip(), safe="")
    if host in ("youtube.com", "youtu.be", "music.youtube.com"):
        return f"https://www.youtube.com/oembed?format=json&url={encoded}"
    if host in ("vimeo.com", "player.vimeo.com"):
        return f"https://vimeo.com/api/oembed.json?url={encoded}"
    if host == "soundcloud.com":
        return f"https://soundcloud.com/oembed?format=json&url={encoded}"
    if host == "tiktok.com":
        return f"https://www.tiktok.com/oembed?url={encoded}"
    return None


class ProbeWorker(QThread):
    quick_preview = Signal(str, dict, bytes)
    probed = Signal(str, dict, bytes)
    failed = Signal(str, str)

    def __init__(self, url: str, opts: DownloadOptions, parent=None):
        super().__init__(parent)
        self.url = url
        self.opts = opts.copy()

    def run(self):
        done_event = threading.Event()
        quick_state: dict = {"thumb": b"", "lock": threading.Lock()}

        # Stage 1: Instant oEmbed preview (~0.15-0.35s) when no proxy is configured
        endpoint = _oembed_endpoint(self.url) if not self.opts.proxy.strip() else None
        if endpoint:
            def _fetch_quick():
                try:
                    if self.isInterruptionRequested() or done_event.is_set():
                        return
                    req = urllib.request.Request(endpoint, headers={"User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=2.5) as resp:
                        meta = json.loads(resp.read().decode("utf-8", errors="replace"))
                    thumb_b = b""
                    turl = meta.get("thumbnail_url") or ""
                    if turl.startswith(("http://", "https://")) and not self.isInterruptionRequested():
                        try:
                            treq = urllib.request.Request(turl, headers={"User-Agent": "Mozilla/5.0"})
                            with urllib.request.urlopen(treq, timeout=2.5) as tresp:
                                thumb_b = tresp.read()
                        except Exception:
                            thumb_b = b""
                    if thumb_b:
                        with quick_state["lock"]:
                            quick_state["thumb"] = thumb_b
                    if not self.isInterruptionRequested() and not done_event.is_set():
                        self.quick_preview.emit(
                            self.url,
                            {
                                "title": meta.get("title") or "",
                                "uploader": meta.get("author_name") or "",
                                "_quick": True,
                            },
                            thumb_b,
                        )
                except Exception:
                    pass

            threading.Thread(target=_fetch_quick, daemon=True).start()

        # Stage 2: Full yt-dlp -J metadata & stream extraction (draining pipes continuously)
        cmd = build_probe_command(self.url, self.opts)
        proc = None
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=_utf8_env(),
                creationflags=_NO_WINDOW,
            )
            out_chunks: list[bytes] = []
            err_chunks: list[bytes] = []

            def _drain(stream, bucket: list[bytes]) -> None:
                try:
                    while True:
                        chunk = stream.read(65536)
                        if not chunk:
                            break
                        bucket.append(chunk)
                except Exception:
                    pass
                finally:
                    try:
                        stream.close()
                    except Exception:
                        pass

            t_out = threading.Thread(target=_drain, args=(proc.stdout, out_chunks), daemon=True)
            t_err = threading.Thread(target=_drain, args=(proc.stderr, err_chunks), daemon=True)
            t_out.start()
            t_err.start()

            deadline = time.monotonic() + 45.0
            while proc.poll() is None:
                if self.isInterruptionRequested():
                    done_event.set()
                    kill_process_tree(proc.pid)
                    try:
                        proc.wait(timeout=2)
                    except Exception:
                        pass
                    t_out.join(timeout=1.0)
                    t_err.join(timeout=1.0)
                    self.failed.emit(self.url, "Analysis cancelled.")
                    return
                if time.monotonic() > deadline:
                    done_event.set()
                    kill_process_tree(proc.pid)
                    try:
                        proc.wait(timeout=2)
                    except Exception:
                        pass
                    t_out.join(timeout=1.0)
                    t_err.join(timeout=1.0)
                    self.failed.emit(self.url, "Analysis timed out after 45s.")
                    return
                self.msleep(40)

            t_out.join(timeout=3.0)
            t_err.join(timeout=3.0)
            stdout = b"".join(out_chunks).decode("utf-8", errors="replace").strip()
            stderr = b"".join(err_chunks).decode("utf-8", errors="replace").strip()
            if proc.returncode != 0 or not stdout:
                done_event.set()
                detail = stderr or stdout or f"Exit code {proc.returncode}"
                self.failed.emit(self.url, detail)
                return

            first_line = stdout.splitlines()[0]
            info = json.loads(first_line)

            with quick_state["lock"]:
                thumb_bytes = quick_state["thumb"]

            if not thumb_bytes:
                thumb_url = info.get("thumbnail") or ""
                if not thumb_url and isinstance(info.get("thumbnails"), list) and info["thumbnails"]:
                    thumb_url = info["thumbnails"][-1].get("url", "")
                if not thumb_url and isinstance(info.get("entries"), list) and info["entries"]:
                    first_entry = info["entries"][0] or {}
                    thumb_url = first_entry.get("thumbnail") or ""
                    if not thumb_url and isinstance(first_entry.get("thumbnails"), list) and first_entry["thumbnails"]:
                        thumb_url = first_entry["thumbnails"][-1].get("url", "")

                if thumb_url and thumb_url.startswith(("http://", "https://")) and not self.isInterruptionRequested():
                    try:
                        req = urllib.request.Request(thumb_url, headers={"User-Agent": "Mozilla/5.0"})
                        with urllib.request.urlopen(req, timeout=4) as resp:
                            thumb_bytes = resp.read()
                    except Exception:
                        thumb_bytes = b""

            done_event.set()
            if not self.isInterruptionRequested():
                self.probed.emit(self.url, info, thumb_bytes)
        except Exception as exc:
            done_event.set()
            if proc and proc.poll() is None:
                kill_process_tree(proc.pid)
                try:
                    proc.wait(timeout=2)
                except Exception:
                    pass
            self.failed.emit(self.url, str(exc))


class DownloadWorker(QThread):
    item_started = Signal(int, str)
    progress_updated = Signal(int, float, str, str, str)
    file_completed = Signal(int, str)
    item_finished = Signal(int, bool, str)
    log_line = Signal(str, str)
    batch_finished = Signal(int, int, bool)

    def __init__(self, items: list[tuple[int, str]], opts: DownloadOptions, parent=None):
        super().__init__(parent)
        self.items = list(items)
        self.opts = opts.copy()

    def _classify_level(self, line: str) -> str:
        low = line.lower()
        if line.startswith("ERROR:") or "error:" in low or "traceback" in low:
            return "error"
        if line.startswith("WARNING:") or "warning:" in low:
            return "warning"
        if line.startswith(("[Merger]", "[ExtractAudio]", "[Metadata]", "[EmbedThumbnail]", "[SponsorBlock]")):
            return "accent"
        return "info"

    def run(self):
        completed = 0
        total = len(self.items)
        cancelled = False

        for idx, (row_id, url) in enumerate(self.items):
            if self.isInterruptionRequested():
                cancelled = True
                break

            self.item_started.emit(row_id, url)
            cmd = build_command([url], self.opts, for_execution=True)
            self.log_line.emit(f"▶ [{idx + 1}/{total}] Starting: {url}", "accent")

            proc = None
            reported_files: set[str] = set()
            last_candidate_file = ""
            error_tail = ""

            try:
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    env=_utf8_env(),
                    creationflags=_NO_WINDOW,
                )
            except Exception as exc:
                msg = f"Failed to launch yt-dlp: {exc}"
                self.log_line.emit(msg, "error")
                self.item_finished.emit(row_id, False, msg)
                continue

            line_queue: queue.Queue[str | None] = queue.Queue()

            def _reader():
                try:
                    assert proc.stdout is not None
                    for raw in iter(proc.stdout.readline, b""):
                        line_queue.put(raw.decode("utf-8", errors="replace").rstrip("\r\n"))
                finally:
                    line_queue.put(None)

            reader_thread = threading.Thread(target=_reader, daemon=True)
            reader_thread.start()

            eof = False
            while not eof:
                if self.isInterruptionRequested():
                    cancelled = True
                    self.log_line.emit("⏹ Cancellation requested, terminating process tree…", "warning")
                    kill_process_tree(proc.pid)
                    break

                try:
                    line = line_queue.get(timeout=0.1)
                except queue.Empty:
                    if proc.poll() is not None and not reader_thread.is_alive():
                        break
                    continue

                if line is None:
                    eof = True
                    break

                if not line.strip():
                    continue

                parsed = parse_progress_line(line)
                if parsed:
                    kind = parsed["kind"]
                    if kind == "download":
                        pct = parsed["percent"]
                        status = parsed["status"]
                        if status == "finished" and pct is None:
                            pct = 100.0
                        speed_s = f"{format_bytes(parsed['speed'])}/s" if parsed["speed"] else "—"
                        eta_s = format_eta(parsed["eta"])
                        size_s = (
                            f"{format_bytes(parsed['downloaded'])} / {format_bytes(parsed['total'])}"
                            if parsed["total"]
                            else format_bytes(parsed["downloaded"])
                        )
                        pl_prefix = ""
                        if parsed["playlist_index"] and parsed["playlist_count"]:
                            pl_prefix = f"[{parsed['playlist_index']}/{parsed['playlist_count']}] "
                        elif parsed["playlist_index"]:
                            pl_prefix = f"[#{parsed['playlist_index']}] "
                        title = parsed["title"] or url
                        detail = f"{pl_prefix}{title} · {size_s}"
                        self.progress_updated.emit(
                            row_id,
                            -1.0 if pct is None else pct,
                            speed_s,
                            eta_s,
                            detail,
                        )
                        continue

                    if kind == "postprocess":
                        pp_name = parsed["postprocessor"] or "Post-processing"
                        title = parsed["title"] or url
                        self.progress_updated.emit(row_id, 99.5, "Processing", "00:00", f"{pp_name} · {title}")
                        continue

                    if kind == "file":
                        fpath = parsed["path"]
                        if fpath not in reported_files:
                            reported_files.add(fpath)
                            self.file_completed.emit(row_id, fpath)
                        self.log_line.emit(f"✓ Saved: {fpath}", "ok")
                        continue

                dest = extract_destination_path(line)
                if dest:
                    last_candidate_file = dest

                level = self._classify_level(line)
                if level == "error":
                    error_tail = line
                self.log_line.emit(line, level)

            rc = proc.wait()
            if cancelled or self.isInterruptionRequested():
                cancelled = True
                self.item_finished.emit(row_id, False, "Cancelled")
                break

            if rc == 0:
                if not reported_files and last_candidate_file and Path(last_candidate_file).exists():
                    reported_files.add(last_candidate_file)
                    self.file_completed.emit(row_id, last_candidate_file)
                completed += 1
                self.progress_updated.emit(row_id, 100.0, "Done", "00:00", "Download complete")
                self.item_finished.emit(row_id, True, "Done")
            else:
                msg = error_tail or f"Failed (exit code {rc})"
                self.item_finished.emit(row_id, False, msg)

        self.batch_finished.emit(completed, total, cancelled)


class UtilityWorker(QThread):
    output_line = Signal(str, str)
    targets_detected = Signal(list)
    finished_report = Signal(bool, str)

    def __init__(self, action: str, ytdlp_path: str = "", extra: str = "", parent=None):
        super().__init__(parent)
        self.action = action  # update | rm_cache | impersonate
        self.ytdlp_path = ytdlp_path
        self.extra = extra

    def run(self):
        exe = resolve_ytdlp_executable(self.ytdlp_path)
        if not exe:
            self.finished_report.emit(False, "yt-dlp executable not found.")
            return

        if self.action == "update":
            channel = self.extra.strip() or "stable"
            cmd = [exe, "--update-to", f"{channel}@latest"]
            title = f"Updating yt-dlp ({channel})"
        elif self.action == "rm_cache":
            cmd = [exe, "--rm-cache-dir"]
            title = "Clearing yt-dlp cache"
        elif self.action == "impersonate":
            cmd = [exe, "--list-impersonate-targets"]
            title = "Detecting impersonate targets"
        else:
            self.finished_report.emit(False, f"Unknown action: {self.action}")
            return

        self.output_line.emit(f"▶ {title}…", "accent")
        try:
            res = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=_utf8_env(),
                creationflags=_NO_WINDOW,
                timeout=60,
            )
            out = res.stdout.strip()
            for ln in out.splitlines():
                self.output_line.emit(ln, "info")

            if self.action == "impersonate" and res.returncode == 0:
                targets: list[str] = []
                for ln in out.splitlines():
                    s = ln.strip()
                    if not s or s.startswith("[") or s.startswith("Client") or s.startswith("-"):
                        continue
                    cols = re.split(r"\s{2,}", s)
                    if len(cols) >= 2:
                        client = cols[0].strip().lower()
                        os_name = cols[1].strip().lower()
                        targets.append(f"{client}:{os_name}")
                    elif cols:
                        targets.append(cols[0].strip().lower())
                self.targets_detected.emit(targets)

            ok = res.returncode == 0
            summary = f"{title}: completed." if ok else f"{title}: exited with code {res.returncode}."
            self.finished_report.emit(ok, summary)
        except Exception as exc:
            self.output_line.emit(str(exc), "error")
            self.finished_report.emit(False, f"{title} failed: {exc}")
