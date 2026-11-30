"""Comprehensive tests for Ilaria YT-DLP: MP4 defaults, command builder, presets, yt-dlp CLI flags, and Qt UI."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from command_builder import (
    build_command,
    build_probe_command,
    detect_js_runtime,
    extract_destination_path,
    format_command_preview,
    parse_extra_args,
    parse_progress_line,
    resolve_ffmpeg_executable,
    resolve_ytdlp_executable,
)
from options_model import (
    BUILTIN_PRESETS,
    DownloadOptions,
    apply_preset_patch,
    load_user_preset,
    save_user_preset,
)


class CommandBuilderTests(unittest.TestCase):
    def test_default_is_mp4_and_audio_only_guards_mp4(self):
        opts = DownloadOptions()
        self.assertEqual(opts.merge_output_format, "mp4")
        self.assertEqual(opts.remux_video, "mp4")
        self.assertEqual(opts.audio_codec, "aac")

        cmd = build_command(["https://example.com/watch?v=1"], opts)
        self.assertEqual(cmd[cmd.index("--merge-output-format") + 1], "mp4")
        self.assertEqual(cmd[cmd.index("--remux-video") + 1], "mp4")
        self.assertIn("acodec:aac", cmd[cmd.index("-S") + 1])

        # Audio-only mode and extract_audio must suppress video MP4 container flags
        opts_audio = DownloadOptions(mode="audio_only", extract_audio=True, audio_format="mp3", audio_quality="0")
        cmd_a = build_command(["https://example.com/1"], opts_audio)
        self.assertEqual(cmd_a[cmd_a.index("-f") + 1], "ba/b")
        self.assertIn("-x", cmd_a)
        self.assertNotIn("--merge-output-format", cmd_a)
        self.assertNotIn("--remux-video", cmd_a)

        opts_audio_no_x = DownloadOptions(
            mode="audio_only",
            extract_audio=False,
            recode_video="mp4",
            video_multistreams=True,
            custom_format="137+140",
        )
        cmd_a2 = build_command(["https://example.com/1"], opts_audio_no_x)
        self.assertEqual(cmd_a2[cmd_a2.index("-f") + 1], "ba/b")
        self.assertIn("-x", cmd_a2)
        self.assertEqual(cmd_a2[cmd_a2.index("--audio-format") + 1], "mp3")
        self.assertNotIn("--merge-output-format", cmd_a2)
        self.assertNotIn("--remux-video", cmd_a2)
        self.assertNotIn("--recode-video", cmd_a2)
        self.assertNotIn("--video-multistreams", cmd_a2)
        self.assertNotIn("137+140", cmd_a2)

    def test_modes_and_codecs(self):
        opts = DownloadOptions(mode="video_audio", max_resolution="1080", max_fps="60", video_codec="h264", audio_codec="aac")
        cmd = build_command(["https://example.com/watch?v=1"], opts)
        self.assertIn("-f", cmd)
        self.assertEqual(cmd[cmd.index("-f") + 1], "bv*[height<=1080][fps<=60]+ba/b[height<=1080][fps<=60]/bv*+ba/b")
        self.assertIn("-S", cmd)
        self.assertEqual(cmd[cmd.index("-S") + 1], "vcodec:h264,acodec:aac")
        self.assertEqual(cmd[-2:], ["--", "https://example.com/watch?v=1"])

        opts_vid = DownloadOptions(mode="video_only", max_resolution="720")
        cmd_v = build_command(["https://example.com/1"], opts_vid)
        self.assertEqual(cmd_v[cmd_v.index("-f") + 1], "bv*[height<=720]/bv*")

        opts_cust = DownloadOptions(mode="custom", custom_format="137+140")
        cmd_c = build_command(["https://example.com/1"], opts_cust)
        self.assertEqual(cmd_c[cmd_c.index("-f") + 1], "137+140")

        opts_alias = DownloadOptions(mode="preset_alias", preset_alias="mp4")
        cmd_t = build_command(["https://example.com/1"], opts_alias)
        self.assertIn("-t", cmd_t)
        self.assertEqual(cmd_t[cmd_t.index("-t") + 1], "mp4")

    def test_sponsorblock_and_poi_guard(self):
        opts = DownloadOptions(
            sponsorblock_mode="custom",
            sponsorblock_categories={
                "sponsor": "remove",
                "intro": "mark",
                "poi_highlight": "remove",  # must be guarded from remove!
                "chapter": "mark",
            },
            sponsorblock_chapter_title="[SB] %(category_names)l",
            sponsorblock_api="https://sponsor.ajay.app",
        )
        cmd = build_command(["https://youtu.be/abc"], opts)
        mark_val = cmd[cmd.index("--sponsorblock-mark") + 1]
        rem_val = cmd[cmd.index("--sponsorblock-remove") + 1]
        self.assertIn("intro", mark_val)
        self.assertIn("chapter", mark_val)
        self.assertEqual(rem_val, "sponsor")
        self.assertNotIn("poi_highlight", rem_val)

        opts_no = DownloadOptions(sponsorblock_mode="no_sponsorblock")
        self.assertIn("--no-sponsorblock", build_command(["https://youtu.be/abc"], opts_no))

    def test_js_runtime_and_sleep_and_replace_metadata(self):
        opts = DownloadOptions(
            js_runtime="node",
            js_runtime_path=r"C:\Tools\node.exe",
            sleep_interval="5",
            max_sleep_interval="15",
            replace_in_metadata="title | Official | Clean",
            cookies_from_browser="firefox",
            cookies_browser_profile="default-release",
            cookies_browser_container="personal",
        )
        cmd = build_command(["https://youtu.be/abc"], opts)
        idx_nojs = cmd.index("--no-js-runtimes")
        idx_js = cmd.index("--js-runtimes")
        self.assertLess(idx_nojs, idx_js)
        self.assertEqual(cmd[idx_js + 1], r"node:C:\Tools\node.exe")
        self.assertEqual(cmd[cmd.index("--sleep-interval") + 1], "5")
        self.assertEqual(cmd[cmd.index("--max-sleep-interval") + 1], "15")

        rep_idx = cmd.index("--replace-in-metadata")
        self.assertEqual(cmd[rep_idx + 1:rep_idx + 4], ["title", "Official", "Clean"])

        ck_idx = cmd.index("--cookies-from-browser")
        self.assertEqual(cmd[ck_idx + 1], "firefox:default-release::personal")

        # max_sleep_interval must NOT be emitted when sleep_interval is empty
        opts_nosleep = DownloadOptions(sleep_interval="", max_sleep_interval="15")
        self.assertNotIn("--max-sleep-interval", build_command(["https://youtu.be/abc"], opts_nosleep))

    def test_extra_args_windows_and_preview_vs_exec(self):
        tokens = parse_extra_args(r'--output "C:\My Videos\%(title)s.%(ext)s" --geo-bypass-country US')
        self.assertEqual(tokens, ["--output", r"C:\My Videos\%(title)s.%(ext)s", "--geo-bypass-country", "US"])

        opts = DownloadOptions(password="supersecret123", extra_args="--no-mtime")
        preview_cmd = build_command(["https://youtu.be/abc"], opts, for_execution=False)
        self.assertFalse(any("ILARIA_" in a for a in preview_cmd))
        preview_str = format_command_preview(preview_cmd, mask_secrets=True)
        self.assertNotIn("supersecret123", preview_str)
        self.assertIn("***", preview_str)

        exec_cmd = build_command(["https://youtu.be/abc"], opts, for_execution=True)
        self.assertTrue(any("ILARIA_DL|" in a for a in exec_cmd))
        self.assertTrue(any("ILARIA_FILE|" in a for a in exec_cmd))

    def test_progress_and_destination_parsers(self):
        dl = parse_progress_line(
            "ILARIA_DL|downloading|5242880|10485760|NA|1048576|5| 50.0%|2|5|Demo Video"
        )
        self.assertIsNotNone(dl)
        self.assertEqual(dl["kind"], "download")
        self.assertAlmostEqual(dl["percent"], 50.0)
        self.assertEqual(dl["playlist_index"], 2)
        self.assertEqual(dl["playlist_count"], 5)

        pp = parse_progress_line("ILARIA_PP|started|Merger|Demo Video")
        self.assertEqual(pp, {"kind": "postprocess", "status": "started", "postprocessor": "Merger", "title": "Demo Video"})

        f = parse_progress_line(r"ILARIA_FILE|C:\Downloads\Video.mp4")
        self.assertEqual(f, {"kind": "file", "path": r"C:\Downloads\Video.mp4"})
        self.assertEqual(
            extract_destination_path(r'[Merger] Merging formats into "C:\Downloads\Out.mp4"'),
            r"C:\Downloads\Out.mp4",
        )

    def test_options_roundtrip_and_presets(self):
        for name, patch in BUILTIN_PRESETS.items():
            opts = apply_preset_patch(DownloadOptions(), patch)
            restored = DownloadOptions.from_dict(opts.to_dict())
            self.assertEqual(opts.to_dict(), restored.to_dict(), f"Roundtrip failed for {name}")

        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp)
            opts = DownloadOptions(mode="audio_only", extract_audio=True, audio_format="flac", sub_langs="en")
            save_user_preset(pdir, "Test FLAC", opts)
            loaded = load_user_preset(pdir, "Test FLAC")
            self.assertEqual(loaded.audio_format, "flac")
            self.assertEqual(loaded.sub_langs, "en")

    def test_bundled_bin_discovery_and_env_path(self):
        from unittest.mock import patch
        import command_builder
        import workers

        with tempfile.TemporaryDirectory() as tmp:
            app_root = Path(tmp)
            bin_dir = app_root / "bin"
            bin_dir.mkdir(parents=True, exist_ok=True)
            for name in ("yt-dlp.exe", "ffmpeg.exe", "deno.exe"):
                (bin_dir / name).write_bytes(b"")

            with patch.object(command_builder, "APP_ROOT", app_root), patch.object(workers, "APP_ROOT", app_root):
                self.assertEqual(resolve_ytdlp_executable(), str(bin_dir / "yt-dlp.exe"))
                self.assertEqual(resolve_ffmpeg_executable(), str(bin_dir / "ffmpeg.exe"))
                self.assertEqual(detect_js_runtime(), ("deno", str(bin_dir / "deno.exe")))
                env = workers._utf8_env()
                self.assertTrue(env["PATH"].startswith(str(bin_dir)))

    def test_smart_auto_playlist_prevents_mix_loop(self):
        cmd_mix = build_command(["https://youtu.be/DHOr1eZQKps?list=RDDHOr1eZQKps"], DownloadOptions())
        self.assertIn("--no-playlist", cmd_mix)
        self.assertNotIn("--yes-playlist", cmd_mix)

        cmd_watch_mix = build_command(
            ["https://www.youtube.com/watch?v=DHOr1eZQKps&list=RDDHOr1eZQKps"],
            DownloadOptions(mode="audio_only", extract_audio=True),
        )
        self.assertIn("--no-playlist", cmd_watch_mix)

        cmd_shorts = build_command(["https://www.youtube.com/shorts/abc123?list=PL123"], DownloadOptions())
        self.assertIn("--no-playlist", cmd_shorts)

        cmd_pl = build_command(["https://www.youtube.com/playlist?list=PL123"], DownloadOptions())
        self.assertNotIn("--no-playlist", cmd_pl)

        cmd_yes = build_command(
            ["https://youtu.be/DHOr1eZQKps?list=RDDHOr1eZQKps"],
            DownloadOptions(playlist_mode="playlist"),
        )
        self.assertIn("--yes-playlist", cmd_yes)
        self.assertNotIn("--no-playlist", cmd_yes)

        cmd_items = build_command(
            ["https://youtu.be/DHOr1eZQKps?list=RDDHOr1eZQKps"],
            DownloadOptions(playlist_items="1:3"),
        )
        self.assertNotIn("--no-playlist", cmd_items)

    def test_extract_max_resolution_cases(self):
        from tabs.queue_panel import _extract_max_resolution

        txt_4k, tip_4k = _extract_max_resolution({
            "formats": [
                {"ext": "mp4", "width": 1920, "height": 1080, "fps": 60, "vcodec": "avc1"},
                {"ext": "webm", "width": 3840, "height": 2160, "fps": 60, "vcodec": "vp9"},
            ]
        })
        self.assertEqual(txt_4k, "Max: 4K")
        self.assertIn("3840×2160", tip_4k)
        self.assertIn("2160p", tip_4k)

        txt_1080, _ = _extract_max_resolution({
            "formats": [{"ext": "mp4", "width": 1920, "height": 1080, "vcodec": "avc1"}]
        })
        self.assertEqual(txt_1080, "Max: 1080p")

        txt_vert, _ = _extract_max_resolution({
            "formats": [{"ext": "mp4", "width": 1080, "height": 1920, "vcodec": "avc1"}]
        })
        self.assertEqual(txt_vert, "Max: 1080p")

        # Storyboard mhtml entries must be ignored
        txt_sb, _ = _extract_max_resolution({
            "formats": [
                {"ext": "mhtml", "width": 4800, "height": 2700, "format_note": "storyboard"},
                {"ext": "mp4", "width": 1280, "height": 720, "vcodec": "avc1"},
            ]
        })
        self.assertEqual(txt_sb, "Max: 720p")

        txt_audio, _ = _extract_max_resolution({
            "formats": [{"ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2"}]
        })
        self.assertEqual(txt_audio, "Audio only")

        txt_pl, _ = _extract_max_resolution({"_type": "playlist", "entries": [{"id": "1"}]})
        self.assertEqual(txt_pl, "Max: Playlist")

        txt_empty, _ = _extract_max_resolution({})
        self.assertEqual(txt_empty, "Max: —")

    def test_twitch_support_scoping_presets_and_masking(self):
        # Single Twitch URLs must use --no-playlist; channel/collection lists use --flat-playlist
        single_urls = (
            "https://www.twitch.tv/videos/123456",
            "https://www.twitch.tv/shroud",
            "https://clips.twitch.tv/FunClip",
            "https://www.twitch.tv/shroud/clip/FunClip",
        )
        for u in single_urls:
            p_cmd = build_probe_command(u, DownloadOptions())
            self.assertIn("--no-playlist", p_cmd, u)
            self.assertNotIn("--flat-playlist", p_cmd, u)

        list_urls = (
            "https://www.twitch.tv/shroud/videos",
            "https://www.twitch.tv/shroud/clips",
            "https://www.twitch.tv/shroud/collections",
            "https://www.twitch.tv/collections/abc123",
        )
        for u in list_urls:
            p_cmd = build_probe_command(u, DownloadOptions())
            self.assertIn("--flat-playlist", p_cmd, u)
            self.assertNotIn("--no-playlist", p_cmd, u)

        tw_opts = DownloadOptions(
            twitch_oauth_token="oauth:my_secret_token_99",
            twitch_client_id="kimne78kx",
            twitch_download_chat=True,
        )
        cmd_tw = build_command(["https://www.twitch.tv/videos/123456"], tw_opts)
        self.assertEqual(cmd_tw[cmd_tw.index("--add-headers") + 1], "Authorization: OAuth my_secret_token_99")
        self.assertEqual(cmd_tw[cmd_tw.index("--extractor-args") + 1], "twitch:client_id=kimne78kx")
        self.assertIn("--write-subs", cmd_tw)
        self.assertEqual(cmd_tw[cmd_tw.index("--sub-langs") + 1], "rechat")

        tw_merged_opts = DownloadOptions(
            write_subs=True,
            sub_langs="en",
            twitch_download_chat=True,
        )
        cmd_merged = build_command(["https://www.twitch.tv/videos/123456"], tw_merged_opts)
        self.assertEqual(cmd_merged[cmd_merged.index("--sub-langs") + 1], "en,rechat")

        # Non-Twitch URLs must never receive Twitch auth headers, client_id, or rechat
        cmd_yt = build_command(["https://www.youtube.com/watch?v=dQw4w9WgXcQ"], tw_opts)
        self.assertNotIn("Authorization: OAuth my_secret_token_99", cmd_yt)
        self.assertNotIn("twitch:client_id=kimne78kx", cmd_yt)
        self.assertNotIn("--write-subs", cmd_yt)
        self.assertNotIn("rechat", cmd_yt)

        # Probe command should scope Twitch secrets too
        probe_tw = build_probe_command("https://www.twitch.tv/videos/123456", tw_opts)
        self.assertIn("Authorization: OAuth my_secret_token_99", probe_tw)
        self.assertIn("twitch:client_id=kimne78kx", probe_tw)
        probe_yt = build_probe_command("https://www.youtube.com/watch?v=dQw4w9WgXcQ", tw_opts)
        self.assertNotIn("Authorization: OAuth my_secret_token_99", probe_yt)
        self.assertNotIn("twitch:client_id=kimne78kx", probe_yt)

        # Live CLI Preview must mask the Authorization token
        preview_tw = format_command_preview(cmd_tw, mask_secrets=True)
        self.assertIn("Authorization: ***", preview_tw)
        self.assertNotIn("my_secret_token_99", preview_tw)

        # Built-in presets must preserve Twitch credentials
        patched = apply_preset_patch(tw_opts, BUILTIN_PRESETS["Twitch VOD Fast (MP4, 8 Fragments)"])
        self.assertEqual(patched.twitch_oauth_token, "oauth:my_secret_token_99")
        self.assertEqual(patched.twitch_client_id, "kimne78kx")
        self.assertEqual(patched.concurrent_fragments, 8)


class RealYtDlpCliValidationTests(unittest.TestCase):
    def test_presets_and_kitchen_sink_accepted_by_ytdlp(self):
        exe = resolve_ytdlp_executable()
        self.assertTrue(exe, "yt-dlp executable must be installed on PATH")

        # Validate every built-in preset
        for name, patch in BUILTIN_PRESETS.items():
            opts = apply_preset_patch(DownloadOptions(), patch)
            cmd = build_command([], opts, for_execution=True)
            test_cmd = [cmd[0], "--ignore-config", *cmd[1:], "--version"]
            res = subprocess.run(test_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
            self.assertEqual(res.returncode, 0, f"Preset '{name}' failed yt-dlp CLI parse: {res.stderr}")

        # Validate kitchen-sink option flags across all tabs
        kitchen = DownloadOptions(
            mode="video_audio",
            max_resolution="1080",
            max_fps="60",
            video_codec="h264",
            audio_codec="aac",
            merge_output_format="mkv",
            format_sort="res,fps",
            format_sort_force=True,
            prefer_free_formats=True,
            video_multistreams=True,
            audio_multistreams=True,
            check_formats="no_check",
            extract_audio=True,
            audio_format="opus",
            audio_quality="192K",
            remux_video="mkv",
            embed_metadata=True,
            embed_thumbnail=True,
            embed_chapters=True,
            embed_subs=True,
            embed_info_json=True,
            xattrs=True,
            split_chapters=True,
            remove_chapters="Intro",
            force_keyframes_at_cuts=True,
            convert_thumbnails="png",
            keep_video=True,
            no_post_overwrites=True,
            fixup="warn",
            concat_playlist="never",
            parse_metadata="title:%(title)s",
            replace_in_metadata="title | foo | bar",
            postprocessor_args="ffmpeg:-v quiet",
            exec_cmd="after_move:echo %(filepath)q",
            write_subs=True,
            write_auto_subs=True,
            sub_langs="en",
            sub_format="srt/best",
            convert_subs="srt",
            write_thumbnail=True,
            write_description=True,
            write_info_json=True,
            clean_info_json=False,
            write_comments=True,
            write_playlist_metafiles=False,
            internet_shortcut="url",
            temp_dir=tempfile.gettempdir(),
            restrict_filenames=True,
            windows_filenames=True,
            trim_filenames=120,
            overwrite_mode="no_overwrites",
            continue_dl=False,
            use_part=False,
            mtime=True,
            playlist_mode="single",
            playlist_items="1:3",
            max_downloads=5,
            skip_playlist_after_errors=2,
            playlist_random=True,
            use_download_archive=True,
            download_archive_path="archive.txt",
            break_on_existing=True,
            break_per_input=True,
            force_write_archive=True,
            date_after="20200101",
            min_filesize="100K",
            max_filesize="500M",
            age_limit=18,
            match_filters="!is_live",
            download_sections="*00:00:10-00:00:20",
            live_from_start=True,
            wait_for_video="5-15",
            hls_use_mpegts="on",
            sponsorblock_mode="custom",
            sponsorblock_categories={"sponsor": "remove", "intro": "mark", "chapter": "mark"},
            sponsorblock_chapter_title="[SB] %(category_names)l",
            sponsorblock_api="https://sponsor.ajay.app",
            concurrent_fragments=4,
            limit_rate="5M",
            throttled_rate="100K",
            http_chunk_size="10M",
            buffer_size="16K",
            no_resize_buffer=True,
            retries="5",
            fragment_retries="5",
            file_access_retries="2",
            extractor_retries="2",
            retry_sleep="exp=1:10",
            abort_on_unavailable_fragments=True,
            keep_fragments=True,
            sleep_requests="0.5",
            sleep_interval="2",
            max_sleep_interval="5",
            sleep_subtitles="1",
            proxy="http://127.0.0.1:8080",
            xff="US",
            socket_timeout="15",
            ip_version="ipv4",
            no_check_certificates=True,
            legacy_server_connect=True,
            prefer_insecure=True,
            add_headers="Accept-Language:en-US",
            twitch_oauth_token="tok123",
            twitch_client_id="cid123",
            twitch_download_chat=True,
            js_runtime="deno",
            remote_components="ejs:github",
            downloader="native",
            extractor_args="youtube:player_client=web",
            default_search="auto",
            ignore_dynamic_mpd=True,
            hls_split_discontinuity=True,
            ignore_config=True,
            no_cache_dir=True,
            ignore_errors=True,
            verbose=True,
            no_warnings=True,
            encoding="utf-8",
        )
        cmd = build_command([], kitchen, for_execution=True)
        test_cmd = [cmd[0], "--ignore-config", *cmd[1:], "--version"]
        res = subprocess.run(test_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        self.assertEqual(res.returncode, 0, f"Kitchen-sink CLI validation failed:\n{res.stderr}")

        probe_cmd = build_probe_command("https://youtu.be/dQw4w9WgXcQ", kitchen)
        self.assertEqual(probe_cmd[-2:], ["--", "https://youtu.be/dQw4w9WgXcQ"])
        self.assertIn("--no-playlist", probe_cmd)

        pl_cmd = build_probe_command("https://www.youtube.com/playlist?list=PL123", DownloadOptions())
        self.assertIn("--flat-playlist", pl_cmd)

        vid_in_pl_cmd = build_probe_command("https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=RD123", DownloadOptions())
        self.assertIn("--no-playlist", vid_in_pl_cmd)

    def test_probe_worker_handles_large_stdout_without_deadlock(self):
        from unittest.mock import patch
        from PySide6.QtWidgets import QApplication
        import workers
        from workers import ProbeWorker

        os.environ.setdefault("QT_QPA_PLATFORM", "windows")
        app = QApplication.instance() or QApplication([])

        payload_script = (
            "import json; "
            "print(json.dumps({'title': 'Big Stream', 'uploader': 'Tester', "
            "'formats': [{'format_id': str(i), 'pad': 'x' * 500} for i in range(1200)]}))"
        )
        fake_cmd = [sys.executable, "-c", payload_script]

        results = []
        errors = []
        with patch.object(workers, "build_probe_command", return_value=fake_cmd):
            worker = ProbeWorker("https://example.com/big", DownloadOptions())
            worker.probed.connect(lambda u, info, tb: results.append((u, info, tb)))
            worker.failed.connect(lambda u, err: errors.append((u, err)))
            worker.start()

            deadline = time.monotonic() + 8.0
            while not worker.isFinished() and time.monotonic() < deadline:
                app.processEvents()
                time.sleep(0.02)
            app.processEvents()
            worker.wait(1000)

        self.assertEqual(errors, [])
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][1]["title"], "Big Stream")
        self.assertEqual(len(results[0][1]["formats"]), 1200)

    def test_real_youtube_probe_completes_quickly(self):
        from PySide6.QtWidgets import QApplication
        from workers import ProbeWorker

        os.environ.setdefault("QT_QPA_PLATFORM", "windows")
        app = QApplication.instance() or QApplication([])

        quick_hits = []
        probed_hits = []
        failed_hits = []
        url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
        worker = ProbeWorker(url, DownloadOptions())
        worker.quick_preview.connect(lambda u, q, tb: quick_hits.append((u, q, tb)))
        worker.probed.connect(lambda u, info, tb: probed_hits.append((u, info, tb)))
        worker.failed.connect(lambda u, err: failed_hits.append((u, err)))
        t0 = time.monotonic()
        worker.start()

        deadline = time.monotonic() + 25.0
        while not worker.isFinished() and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.02)
        app.processEvents()
        elapsed = time.monotonic() - t0
        worker.wait(1000)

        self.assertEqual(failed_hits, [], f"Real YouTube probe failed: {failed_hits}")
        self.assertEqual(len(probed_hits), 1, f"Expected full probe within 25s (elapsed={elapsed:.2f}s)")
        self.assertTrue(len(probed_hits[0][1].get("formats") or []) > 0)
        self.assertEqual(len(quick_hits), 1)
        self.assertTrue(bool(quick_hits[0][1].get("title")))


class QtGuiSmokeTests(unittest.TestCase):
    def test_studio_and_picker_smoke_and_screenshots(self):
        from PySide6.QtWidgets import QApplication
        from format_picker import FormatPickerDialog
        import studio
        from studio import Studio
        from theme import load_stylesheet

        with tempfile.TemporaryDirectory() as tmp:
            orig_cfg = studio.CONFIG_FILE
            orig_presets = studio.PRESETS_DIR
            studio.CONFIG_FILE = Path(tmp) / "config.json"
            studio.PRESETS_DIR = Path(tmp) / "presets"
            # Pre-seed stale audio_only mode in config.json to prove startup always defaults to video_audio
            studio.CONFIG_FILE.write_text('{"mode": "audio_only", "extract_audio": true}', encoding="utf-8")
            try:
                self._run_gui_smoke(QApplication, FormatPickerDialog, Studio, load_stylesheet)
            finally:
                studio.CONFIG_FILE = orig_cfg
                studio.PRESETS_DIR = orig_presets

    def _run_gui_smoke(self, QApplication, FormatPickerDialog, Studio, load_stylesheet):
        os.environ.setdefault("QT_QPA_PLATFORM", "windows")
        app = QApplication.instance() or QApplication([])
        app.setStyleSheet(load_stylesheet())

        win = Studio()
        win.show()
        deadline = time.monotonic() + 3.0
        while win.tool_worker is not None and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.02)
        app.processEvents()

        # Verify default startup mode is always Video + Audio (MP4)
        self.assertEqual(win.tab_basic.mode.currentData(), "video_audio")
        self.assertFalse(win.tab_audio_pp.extract_audio.isChecked())
        self.assertEqual(win.tab_basic.merge_output_format.currentData(), "mp4")
        self.assertEqual(win.tab_audio_pp.remux_video.currentText(), "mp4")

        analyzed_urls = []
        win.queue_panel.analyze_requested.connect(analyzed_urls.append)

        # Simulate pasting a URL into url_input via textEdited (context-menu paste path)
        QApplication.clipboard().setText("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        win.queue_panel.url_input.setText("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        win.queue_panel.url_input.textEdited.emit("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        app.processEvents()

        self.assertEqual(win.queue_panel.url_input.text(), "")
        self.assertIn("https://www.youtube.com/watch?v=dQw4w9WgXcQ", analyzed_urls)
        # UI buttons must remain responsive while background probe is active
        self.assertTrue(win.start_btn.isEnabled())
        self.assertTrue(win.queue_panel.add_btn.isEnabled())
        self.assertTrue(win.queue_panel.remove_btn.isEnabled())

        # Quick preview populates title & badges before full probe completes
        win.queue_panel.set_quick_preview(
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            {"title": "Quick Preview Title", "uploader": "Preview Author", "_quick": True},
            b"",
        )
        self.assertEqual(win.queue_panel.media_title.text(), "Quick Preview Title")
        self.assertEqual(win.queue_panel.media_kind_badge.text(), "Preview")

        win.queue_panel.add_urls([
            "https://www.youtube.com/playlist?list=PL1234567890",
        ], auto_analyze=False)
        self.assertEqual(len(win.queue_panel.all_urls()), 2)

        preview = win.tab_advanced.command_preview.toPlainText()
        self.assertIn("--merge-output-format mp4", preview)
        self.assertIn("--remux-video mp4", preview)

        # Capture screenshots in scratch folder if available
        scratch_dir = Path(
            r"C:\Users\scoob\.gemini\antigravity\brain\e7634c51-bc82-43d3-a71e-5da5889dba41\scratch"
        )
        if scratch_dir.parent.exists():
            scratch_dir.mkdir(parents=True, exist_ok=True)
            for idx, fname in (
                (0, "ui_tab_basic.png"),
                (4, "ui_tab_sponsorblock.png"),
                (5, "ui_tab_network.png"),
                (6, "ui_tab_advanced.png"),
            ):
                win.tabs.setCurrentIndex(idx)
                app.processEvents()
                win.grab().save(str(scratch_dir / fname))

        # Test Audio Only adaptive UI + Tab 1 / Tab 2 synchronization + CLI flags
        win.tabs.setCurrentIndex(0)
        win.tab_basic.mode.setCurrentIndex(win.tab_basic.mode.findData("audio_only"))
        app.processEvents()
        self.assertFalse(win.tab_basic.merge_output_format.isVisible())
        self.assertFalse(win.tab_basic.max_resolution.isVisible())
        self.assertFalse(win.tab_basic.video_codec.isVisible())
        self.assertTrue(win.tab_basic.audio_out_format.isVisible())
        self.assertTrue(win.tab_basic.audio_out_quality.isVisible())
        self.assertFalse(win.tab_basic.audio_out_quality.isEditable())
        self.assertFalse(win.tab_audio_pp.audio_quality.isEditable())
        quality_values = {
            win.tab_basic.audio_out_quality.itemData(i)
            for i in range(win.tab_basic.audio_out_quality.count())
        }
        for expected_q in ("0", "320K", "256K", "192K", "128K", "96K", "64K", "5", "10"):
            self.assertIn(expected_q, quality_values)
        self.assertEqual(win.tab_basic.audio_out_format.currentData(), "mp3")
        self.assertEqual(win.tab_basic.audio_out_quality.currentData(), "0")
        self.assertTrue(win.tab_audio_pp.extract_audio.isChecked())
        self.assertFalse(win.tab_audio_pp.remux_video.isEnabled())
        self.assertFalse(win.tab_audio_pp.recode_video.isEnabled())
        audio_preview = win.tab_advanced.command_preview.toPlainText()
        self.assertIn("-f ba/b", audio_preview)
        self.assertIn("-x", audio_preview)
        self.assertIn("--audio-format mp3", audio_preview)
        self.assertIn("--audio-quality 0", audio_preview)
        self.assertNotIn("--merge-output-format", audio_preview)
        self.assertNotIn("--remux-video", audio_preview)
        self.assertNotIn("--recode-video", audio_preview)

        win.tab_basic.audio_out_format.setCurrentIndex(win.tab_basic.audio_out_format.findData("flac"))
        win.tab_basic.audio_out_quality.setCurrentIndex(win.tab_basic.audio_out_quality.findData("320K"))
        app.processEvents()
        self.assertEqual(win.tab_audio_pp.audio_format.currentData(), "flac")
        self.assertEqual(win.tab_audio_pp.audio_quality.currentData(), "320K")
        self.assertIn("--audio-format flac", win.tab_advanced.command_preview.toPlainText())
        self.assertIn("--audio-quality 320K", win.tab_advanced.command_preview.toPlainText())
        self.assertNotIn("kbps", win.tab_advanced.command_preview.toPlainText())
        if scratch_dir.parent.exists():
            win.grab().save(str(scratch_dir / "ui_tab_basic_audio_only.png"))

        # Switch back to video_audio and confirm MP4 defaults return cleanly
        win.tab_basic.mode.setCurrentIndex(win.tab_basic.mode.findData("video_audio"))
        app.processEvents()
        self.assertTrue(win.tab_basic.merge_output_format.isVisible())
        self.assertFalse(win.tab_audio_pp.extract_audio.isChecked())
        self.assertTrue(win.tab_audio_pp.remux_video.isEnabled())
        back_preview = win.tab_advanced.command_preview.toPlainText()
        self.assertIn("--merge-output-format mp4", back_preview)
        self.assertIn("--remux-video mp4", back_preview)

        # Cycle through all 8 tabs
        for i in range(win.tabs.count()):
            win.tabs.setCurrentIndex(i)
            app.processEvents()

        # Test FormatPickerDialog with mock -J payload
        mock_info = {
            "title": "Demo Video Ilaria YT-DLP (4K HDR)",
            "uploader": "Ilaria Channel",
            "duration": 215,
            "formats": [
                {"format_id": "137", "ext": "mp4", "width": 1920, "height": 1080, "fps": 60, "vcodec": "avc1.64002a", "acodec": "none", "vbr": 4200, "filesize": 95_000_000, "format_note": "1080p60"},
                {"format_id": "313", "ext": "webm", "width": 3840, "height": 2160, "fps": 60, "vcodec": "vp9", "acodec": "none", "vbr": 16500, "filesize": 320_000_000, "format_note": "2160p60"},
                {"format_id": "140", "ext": "m4a", "language": "en", "vcodec": "none", "acodec": "mp4a.40.2", "abr": 128, "asr": 44100, "filesize": 3_500_000, "format_note": "medium"},
                {"format_id": "22", "ext": "mp4", "width": 1280, "height": 720, "fps": 30, "vcodec": "avc1.64001F", "acodec": "mp4a.40.2", "filesize": 40_000_000, "format_note": "720p"},
            ],
            "subtitles": {"en": [{"ext": "srt", "name": "English"}], "it": [{"ext": "vtt", "name": "Italian"}]},
            "automatic_captions": {"es": [{"ext": "vtt", "name": "Spanish"}]},
            "chapters": [
                {"start_time": 0, "end_time": 45, "title": "Introduction"},
                {"start_time": 45, "end_time": 215, "title": "Demo"},
            ],
        }
        win.queue_panel.set_probe_result("https://www.youtube.com/watch?v=dQw4w9WgXcQ", mock_info, b"")
        app.processEvents()
        self.assertTrue(win.queue_panel.picker_btn.isEnabled())
        self.assertEqual(win.queue_panel.media_res_badge.text(), "Max: 4K")
        self.assertIn("3840×2160", win.queue_panel.media_res_badge.toolTip())
        self.assertIn("2160p", win.queue_panel.media_res_badge.toolTip())
        self.assertGreaterEqual(win.queue_panel.picker_btn.width(), win.queue_panel.picker_btn.sizeHint().width())
        self.assertGreaterEqual(
            win.queue_panel.media_res_badge.width(), win.queue_panel.media_res_badge.sizeHint().width()
        )
        if scratch_dir.parent.exists():
            win.queue_panel.grab().save(str(scratch_dir / "ui_media_preview_res.png"))

        # Regression test: thumbnail image must leave zero 1px border artifacts after removing items
        from PySide6.QtCore import QBuffer, QByteArray, QIODevice
        from PySide6.QtGui import QColor, QImage

        bright_img = QImage(240, 135, QImage.Format.Format_ARGB32)
        bright_img.fill(QColor(255, 230, 0))
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        bright_img.save(buf, "PNG")
        buf.close()

        win.queue_panel.clear_queue()
        win.queue_panel.add_urls(["https://example.com/thumb-test"], auto_analyze=False)
        win.queue_panel.queue_list.setCurrentRow(0)
        win.queue_panel.set_probe_result(
            "https://example.com/thumb-test",
            {"title": "Thumb Test", "uploader": "Tester", "duration": 10, "formats": []},
            bytes(ba),
        )
        app.processEvents()
        shown_img = win.queue_panel.thumb_label.grab().toImage()
        center_px = shown_img.pixelColor(shown_img.width() // 2, shown_img.height() // 2)
        self.assertGreater(center_px.red(), 200)
        self.assertGreater(center_px.green(), 180)

        win.queue_panel.remove_selected()
        app.processEvents()
        self.assertEqual(win.queue_panel.media_res_badge.text(), "Max: —")
        cleared_img = win.queue_panel.thumb_label.grab().toImage()
        if scratch_dir.parent.exists():
            cleared_img.save(str(scratch_dir / "ui_thumb_cleared.png"))
        for y in range(cleared_img.height()):
            for x in range(cleared_img.width()):
                c = cleared_img.pixelColor(x, y)
                self.assertFalse(
                    c.red() > 160 and c.green() > 160 and c.blue() < 80,
                    f"Residual thumbnail pixel at ({x},{y}): {c.name()}",
                )

        dlg = FormatPickerDialog(mock_info, parent=win)
        dlg.video_table.selectRow(0)
        dlg.audio_table.selectRow(0)
        app.processEvents()
        self.assertEqual(dlg.format_edit.text(), "313+140")
        if scratch_dir.parent.exists():
            dlg.show()
            app.processEvents()
            dlg.grab().save(str(scratch_dir / "ui_format_picker.png"))
            dlg.close()

        win.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
