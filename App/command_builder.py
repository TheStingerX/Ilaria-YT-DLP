"""Pure yt-dlp CLI command construction, tool detection, and output parsing."""
from __future__ import annotations

from pathlib import Path
import re
import shlex
import shutil
import sys
import urllib.parse

from options_model import DownloadOptions, SPONSORBLOCK_CATEGORIES

APP_ROOT = Path(__file__).resolve().parent

PROGRESS_DOWNLOAD_PREFIX = "ILARIA_DL|"
PROGRESS_POSTPROCESS_PREFIX = "ILARIA_PP|"
PRINTED_FILE_PREFIX = "ILARIA_FILE|"

_DOWNLOAD_TEMPLATE = (
    "download:ILARIA_DL|%(progress.status)s|%(progress.downloaded_bytes)s|"
    "%(progress.total_bytes)s|%(progress.total_bytes_estimate)s|%(progress.speed)s|"
    "%(progress.eta)s|%(progress._percent_str)s|%(info.playlist_index)s|"
    "%(info.playlist_count)s|%(info.title)s"
)
_POSTPROCESS_TEMPLATE = (
    "postprocess:ILARIA_PP|%(progress.status)s|%(progress.postprocessor)s|%(info.title)s"
)


def _split_lines(text: str) -> list[str]:
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def parse_extra_args(raw: str) -> list[str]:
    """Split raw extra CLI args reliably on Windows without mangling backslashes."""
    text = (raw or "").strip()
    if not text:
        return []
    try:
        tokens = shlex.split(text, posix=(sys.platform != "win32"))
    except ValueError:
        tokens = text.split()
    cleaned: list[str] = []
    for tok in tokens:
        if len(tok) >= 2 and ((tok[0] == '"' and tok[-1] == '"') or (tok[0] == "'" and tok[-1] == "'")):
            cleaned.append(tok[1:-1])
        else:
            cleaned.append(tok)
    return cleaned


def resolve_ytdlp_executable(configured: str = "") -> str:
    if configured and Path(configured).is_file():
        return str(Path(configured))
    for cand in (
        APP_ROOT / "bin" / "yt-dlp.exe",
        APP_ROOT / "yt-dlp.exe",
        APP_ROOT / ".venv" / "Scripts" / "yt-dlp.exe",
    ):
        if cand.is_file():
            return str(cand)
    return shutil.which("yt-dlp") or ""


def resolve_ffmpeg_executable(configured: str = "") -> str:
    if configured:
        p = Path(configured)
        if p.is_file():
            return str(p)
        if p.is_dir():
            exe = p / "ffmpeg.exe"
            if exe.is_file():
                return str(exe)
    for cand in (
        APP_ROOT / "bin" / "ffmpeg.exe",
        APP_ROOT / "ffmpeg.exe",
        APP_ROOT / "assets" / "ffmpeg.exe",
    ):
        if cand.is_file():
            return str(cand)
    return shutil.which("ffmpeg") or ""


def detect_js_runtime() -> tuple[str, str]:
    bin_dir = APP_ROOT / "bin"
    for name, exe_names in (
        ("deno", ("deno.exe",)),
        ("node", ("node.exe",)),
        ("bun", ("bun.exe",)),
        ("quickjs", ("quickjs.exe", "qjs.exe")),
    ):
        for exe_name in exe_names:
            cand = bin_dir / exe_name
            if cand.is_file():
                return name, str(cand)
    for name in ("deno", "node", "bun", "quickjs"):
        found = shutil.which(name)
        if found:
            return name, found
    return "", ""


def _build_format_selector(opts: DownloadOptions) -> str | None:
    mode = opts.mode
    if mode == "preset_alias":
        return opts.custom_format.strip() or None
    if mode == "custom":
        return opts.custom_format.strip() or None
    if mode == "audio_only":
        return "ba/b"

    if opts.custom_format.strip():
        return opts.custom_format.strip()

    constraints = ""
    if opts.max_resolution not in ("best", "worst"):
        constraints += f"[height<={opts.max_resolution}]"
    if opts.max_fps != "any":
        constraints += f"[fps<={opts.max_fps}]"

    if mode == "video_only":
        if opts.max_resolution == "worst":
            return "wv*"
        return f"bv*{constraints}/bv*" if constraints else "bv*"

    # video_audio
    if opts.max_resolution == "worst":
        return "wv*+wa/w"
    if constraints:
        return f"bv*{constraints}+ba/b{constraints}/bv*+ba/b"
    return "bv*+ba/b"


def _is_twitch_url(url: str) -> bool:
    try:
        host = urllib.parse.urlsplit(url.strip()).netloc.split("@")[-1].split(":")[0].lower()
    except Exception:
        return False
    return host == "twitch.tv" or host.endswith(".twitch.tv")


def _normalize_twitch_oauth(raw: str) -> str:
    tok = (raw or "").strip()
    if not tok:
        return ""
    low = tok.lower()
    if low.startswith("authorization:"):
        tok = tok.split(":", 1)[1].strip()
        low = tok.lower()
    if low.startswith(("oauth ", "oauth:")):
        tok = tok[6:].strip()
    return tok


def _is_playlist_url(url: str) -> bool:
    parsed = urllib.parse.urlsplit(url.strip())
    path = parsed.path.lower()
    if _is_twitch_url(url):
        parts = [p for p in path.split("/") if p]
        if len(parts) >= 2 and parts[0] == "collections":
            return True
        if len(parts) >= 2 and parts[0] != "videos" and parts[1] in ("videos", "clips", "collections"):
            return True
        return False
    if any(seg in path for seg in ("/shorts/", "/live/", "/embed/")):
        return False
    if any(seg in path for seg in ("/playlist", "/sets/", "/album/", "/channel/", "/user/", "/c/")) or path.startswith("/@"):
        return True
    qs = urllib.parse.parse_qs(parsed.query)
    if "list" in qs and "v" not in qs and "youtu.be" not in parsed.netloc.lower():
        return True
    return False


def build_probe_command(url: str, opts: DownloadOptions) -> list[str]:
    exe = resolve_ytdlp_executable(opts.ytdlp_path) or "yt-dlp"
    cmd = [exe, "-J", "--no-warnings", "--ignore-config"]
    if opts.playlist_mode == "single":
        cmd.append("--no-playlist")
    elif opts.playlist_mode == "playlist":
        cmd.append("--flat-playlist")
    else:
        cmd.append("--flat-playlist" if _is_playlist_url(url) else "--no-playlist")

    ffmpeg = resolve_ffmpeg_executable(opts.ffmpeg_location)
    if ffmpeg:
        cmd.extend(["--ffmpeg-location", ffmpeg])
    if opts.proxy.strip():
        cmd.extend(["--proxy", opts.proxy.strip()])
    if opts.geo_verification_proxy.strip():
        cmd.extend(["--geo-verification-proxy", opts.geo_verification_proxy.strip()])
    if opts.impersonate.strip():
        cmd.extend(["--impersonate", opts.impersonate.strip()])
    if opts.no_check_certificates:
        cmd.append("--no-check-certificates")
    if opts.cookies_from_browser != "none":
        spec = opts.cookies_from_browser.strip()
        if opts.cookies_browser_profile.strip():
            spec += f":{opts.cookies_browser_profile.strip()}"
        if opts.cookies_browser_container.strip():
            spec += f"::{opts.cookies_browser_container.strip()}"
        cmd.extend(["--cookies-from-browser", spec])
    if opts.cookies_file.strip():
        cmd.extend(["--cookies", opts.cookies_file.strip()])
    if opts.js_runtime == "none":
        cmd.append("--no-js-runtimes")
    elif opts.js_runtime != "auto":
        rt = f"{opts.js_runtime}:{opts.js_runtime_path.strip()}" if opts.js_runtime_path.strip() else opts.js_runtime
        if opts.js_runtime != "deno":
            cmd.append("--no-js-runtimes")
        cmd.extend(["--js-runtimes", rt])
    if opts.remote_components != "none":
        cmd.extend(["--remote-components", opts.remote_components])
    for line in _split_lines(opts.extractor_args):
        cmd.extend(["--extractor-args", line])
    if _is_twitch_url(url):
        tok = _normalize_twitch_oauth(opts.twitch_oauth_token)
        if tok:
            cmd.extend(["--add-headers", f"Authorization: OAuth {tok}"])
        if opts.twitch_client_id.strip():
            cmd.extend(["--extractor-args", f"twitch:client_id={opts.twitch_client_id.strip()}"])
    cmd.extend(["--", url])
    return cmd


def build_command(
    urls: list[str],
    opts: DownloadOptions,
    *,
    for_execution: bool = False,
) -> list[str]:
    exe = resolve_ytdlp_executable(opts.ytdlp_path) or "yt-dlp"
    cmd: list[str] = [exe]

    # --- Preset alias (-t) ---
    if opts.mode == "preset_alias" and opts.preset_alias:
        cmd.extend(["-t", opts.preset_alias])

    # --- Formats & sorting ---
    fmt = _build_format_selector(opts)
    if fmt:
        cmd.extend(["-f", fmt])

    sort_parts: list[str] = []
    if opts.format_sort.strip():
        sort_parts.append(opts.format_sort.strip())
    if opts.mode not in ("audio_only", "preset_alias") and opts.video_codec != "auto":
        sort_parts.append(f"vcodec:{opts.video_codec}")
    if opts.mode not in ("video_only", "preset_alias") and opts.audio_codec != "auto":
        sort_parts.append(f"acodec:{opts.audio_codec}")
    if sort_parts:
        cmd.extend(["-S", ",".join(sort_parts)])

    is_audio_only = (opts.mode == "audio_only") or opts.extract_audio

    if opts.format_sort_reset:
        cmd.append("--format-sort-reset")
    if opts.format_sort_force:
        cmd.append("--format-sort-force")
    if opts.merge_output_format != "auto" and not is_audio_only:
        cmd.extend(["--merge-output-format", opts.merge_output_format])
    if opts.prefer_free_formats:
        cmd.append("--prefer-free-formats")
    if opts.video_multistreams and not is_audio_only:
        cmd.append("--video-multistreams")
    if opts.audio_multistreams:
        cmd.append("--audio-multistreams")
    if opts.check_formats == "check":
        cmd.append("--check-formats")
    elif opts.check_formats == "check_all":
        cmd.append("--check-all-formats")
    elif opts.check_formats == "no_check":
        cmd.append("--no-check-formats")

    # --- Audio & Post-Processing ---
    if is_audio_only:
        cmd.append("-x")
        if opts.audio_format != "best":
            cmd.extend(["--audio-format", opts.audio_format])
        aq = opts.audio_quality.strip()
        if aq and aq != "5":
            cmd.extend(["--audio-quality", aq])
    if opts.remux_video.strip() and not is_audio_only:
        cmd.extend(["--remux-video", opts.remux_video.strip()])
    if opts.recode_video.strip() and not is_audio_only:
        cmd.extend(["--recode-video", opts.recode_video.strip()])
    if opts.embed_metadata:
        cmd.append("--embed-metadata")
    if opts.embed_thumbnail:
        cmd.append("--embed-thumbnail")
    if opts.embed_chapters:
        cmd.append("--embed-chapters")
    if opts.embed_subs:
        cmd.append("--embed-subs")
    if opts.embed_info_json:
        cmd.append("--embed-info-json")
    if opts.xattrs:
        cmd.append("--xattrs")
    if opts.split_chapters:
        cmd.append("--split-chapters")
    for pattern in _split_lines(opts.remove_chapters):
        cmd.extend(["--remove-chapters", pattern])
    if opts.force_keyframes_at_cuts:
        cmd.append("--force-keyframes-at-cuts")
    if opts.convert_thumbnails != "none":
        cmd.extend(["--convert-thumbnails", opts.convert_thumbnails])
    if opts.keep_video:
        cmd.append("-k")
    if opts.no_post_overwrites:
        cmd.append("--no-post-overwrites")
    if opts.fixup != "detect_or_warn":
        cmd.extend(["--fixup", opts.fixup])
    if opts.concat_playlist != "multi_video":
        cmd.extend(["--concat-playlist", opts.concat_playlist])
    for rule in _split_lines(opts.parse_metadata):
        cmd.extend(["--parse-metadata", rule])
    for line in _split_lines(opts.replace_in_metadata):
        parts = [p.strip() for p in line.split("|", 2)]
        if len(parts) == 3 and all(parts):
            cmd.extend(["--replace-in-metadata", parts[0], parts[1], parts[2]])
    for ppa in _split_lines(opts.postprocessor_args):
        cmd.extend(["--ppa", ppa])
    for pp in _split_lines(opts.use_postprocessor):
        cmd.extend(["--use-postprocessor", pp])
    for ex in _split_lines(opts.exec_cmd):
        cmd.extend(["--exec", ex])

    twitch_target = (not urls) or any(_is_twitch_url(u) for u in urls)

    # --- Subtitles, Thumbnails & Filesystem ---
    want_rechat = opts.twitch_download_chat and twitch_target
    write_subs = opts.write_subs or want_rechat
    if write_subs:
        cmd.append("--write-subs")
    if opts.write_auto_subs:
        cmd.append("--write-auto-subs")

    effective_langs = opts.sub_langs.strip() if (opts.write_subs or opts.write_auto_subs or opts.embed_subs) else ""
    if want_rechat:
        lang_tokens = [t.strip() for t in effective_langs.split(",") if t.strip()]
        low_tokens = {t.lower() for t in lang_tokens}
        if "rechat" not in low_tokens and "all" not in low_tokens:
            lang_tokens.append("rechat")
        effective_langs = ",".join(lang_tokens) if lang_tokens else "rechat"

    if effective_langs:
        cmd.extend(["--sub-langs", effective_langs])
    if (write_subs or opts.write_auto_subs) and opts.sub_format != "best":
        cmd.extend(["--sub-format", opts.sub_format])
    if opts.convert_subs != "none":
        cmd.extend(["--convert-subs", opts.convert_subs])

    if opts.write_thumbnail:
        cmd.append("--write-thumbnail")
    if opts.write_all_thumbnails:
        cmd.append("--write-all-thumbnails")
    if opts.write_description:
        cmd.append("--write-description")
    if opts.write_info_json:
        cmd.append("--write-info-json")
    if not opts.clean_info_json:
        cmd.append("--no-clean-info-json")
    if opts.write_comments:
        cmd.append("--write-comments")
    if not opts.write_playlist_metafiles:
        cmd.append("--no-write-playlist-metafiles")
    if opts.internet_shortcut == "auto":
        cmd.append("--write-link")
    elif opts.internet_shortcut == "url":
        cmd.append("--write-url-link")
    elif opts.internet_shortcut == "webloc":
        cmd.append("--write-webloc-link")
    elif opts.internet_shortcut == "desktop":
        cmd.append("--write-desktop-link")

    if opts.output_dir.strip():
        cmd.extend(["-P", opts.output_dir.strip()])
    if opts.temp_dir.strip():
        cmd.extend(["-P", f"temp:{opts.temp_dir.strip()}"])
    if opts.subtitle_dir.strip():
        cmd.extend(["-P", f"subtitle:{opts.subtitle_dir.strip()}"])
    if opts.thumbnail_dir.strip():
        cmd.extend(["-P", f"thumbnail:{opts.thumbnail_dir.strip()}"])
    if opts.output_template.strip():
        cmd.extend(["-o", opts.output_template.strip()])
    if opts.output_na_placeholder and opts.output_na_placeholder != "NA":
        cmd.extend(["--output-na-placeholder", opts.output_na_placeholder])
    if opts.restrict_filenames:
        cmd.append("--restrict-filenames")
    if opts.windows_filenames:
        cmd.append("--windows-filenames")
    if opts.trim_filenames > 0:
        cmd.extend(["--trim-filenames", str(opts.trim_filenames)])
    if opts.overwrite_mode == "no_overwrites":
        cmd.append("-w")
    elif opts.overwrite_mode == "force_overwrites":
        cmd.append("--force-overwrites")
    if not opts.continue_dl:
        cmd.append("--no-continue")
    if not opts.use_part:
        cmd.append("--no-part")
    if opts.mtime:
        cmd.append("--mtime")

    # --- Playlist, Filters & Sections ---
    if opts.playlist_mode == "single":
        cmd.append("--no-playlist")
    elif opts.playlist_mode == "playlist":
        cmd.append("--yes-playlist")
    elif not opts.playlist_items.strip() and not (urls and all(_is_playlist_url(u) for u in urls)):
        cmd.append("--no-playlist")
    if opts.playlist_items.strip():
        cmd.extend(["-I", opts.playlist_items.strip()])
    if opts.max_downloads > 0:
        cmd.extend(["--max-downloads", str(opts.max_downloads)])
    if opts.skip_playlist_after_errors > 0:
        cmd.extend(["--skip-playlist-after-errors", str(opts.skip_playlist_after_errors)])
    if opts.playlist_random:
        cmd.append("--playlist-random")
    if opts.lazy_playlist:
        cmd.append("--lazy-playlist")
    if opts.flat_playlist:
        cmd.append("--flat-playlist")

    if opts.use_download_archive and opts.download_archive_path.strip():
        cmd.extend(["--download-archive", opts.download_archive_path.strip()])
    if opts.break_on_existing:
        cmd.append("--break-on-existing")
    if opts.break_per_input:
        cmd.append("--break-per-input")
    if opts.force_write_archive:
        cmd.append("--force-write-archive")

    if opts.date_exact.strip():
        cmd.extend(["--date", opts.date_exact.strip()])
    if opts.date_after.strip():
        cmd.extend(["--dateafter", opts.date_after.strip()])
    if opts.date_before.strip():
        cmd.extend(["--datebefore", opts.date_before.strip()])
    if opts.min_filesize.strip():
        cmd.extend(["--min-filesize", opts.min_filesize.strip()])
    if opts.max_filesize.strip():
        cmd.extend(["--max-filesize", opts.max_filesize.strip()])
    if opts.age_limit > 0:
        cmd.extend(["--age-limit", str(opts.age_limit)])
    for flt in _split_lines(opts.match_filters):
        cmd.extend(["--match-filters", flt])
    for flt in _split_lines(opts.break_match_filters):
        cmd.extend(["--break-match-filters", flt])
    for sec in _split_lines(opts.download_sections):
        cmd.extend(["--download-sections", sec])

    if opts.live_from_start:
        cmd.append("--live-from-start")
    if opts.wait_for_video.strip():
        cmd.extend(["--wait-for-video", opts.wait_for_video.strip()])
    if opts.hls_use_mpegts == "on":
        cmd.append("--hls-use-mpegts")
    elif opts.hls_use_mpegts == "off":
        cmd.append("--no-hls-use-mpegts")

    # --- SponsorBlock ---
    sb_mode = opts.sponsorblock_mode
    if sb_mode == "no_sponsorblock":
        cmd.append("--no-sponsorblock")
    elif sb_mode == "mark_all":
        cmd.extend(["--sponsorblock-mark", "all"])
    elif sb_mode == "remove_default":
        cmd.extend(["--sponsorblock-remove", "default"])
    elif sb_mode == "custom":
        can_remove = {cat for cat, _, rem in SPONSORBLOCK_CATEGORIES if rem}
        marks = [cat for cat, val in opts.sponsorblock_categories.items() if val == "mark"]
        removes = [
            cat for cat, val in opts.sponsorblock_categories.items()
            if val == "remove" and cat in can_remove
        ]
        if marks:
            cmd.extend(["--sponsorblock-mark", ",".join(marks)])
        if removes:
            cmd.extend(["--sponsorblock-remove", ",".join(removes)])

    if sb_mode in ("mark_all", "custom") and opts.sponsorblock_chapter_title.strip():
        cmd.extend(["--sponsorblock-chapter-title", opts.sponsorblock_chapter_title.strip()])
    if sb_mode in ("mark_all", "remove_default", "custom") and opts.sponsorblock_api.strip():
        cmd.extend(["--sponsorblock-api", opts.sponsorblock_api.strip()])

    # --- Network, Cookies & Auth ---
    if opts.concurrent_fragments > 1:
        cmd.extend(["-N", str(opts.concurrent_fragments)])
    if opts.limit_rate.strip():
        cmd.extend(["-r", opts.limit_rate.strip()])
    if opts.throttled_rate.strip():
        cmd.extend(["--throttled-rate", opts.throttled_rate.strip()])
    if opts.http_chunk_size.strip():
        cmd.extend(["--http-chunk-size", opts.http_chunk_size.strip()])
    if opts.buffer_size.strip():
        cmd.extend(["--buffer-size", opts.buffer_size.strip()])
    if opts.no_resize_buffer:
        cmd.append("--no-resize-buffer")
    if opts.retries.strip() and opts.retries.strip() != "10":
        cmd.extend(["-R", opts.retries.strip()])
    if opts.fragment_retries.strip() and opts.fragment_retries.strip() != "10":
        cmd.extend(["--fragment-retries", opts.fragment_retries.strip()])
    if opts.file_access_retries.strip() and opts.file_access_retries.strip() != "3":
        cmd.extend(["--file-access-retries", opts.file_access_retries.strip()])
    if opts.extractor_retries.strip() and opts.extractor_retries.strip() != "3":
        cmd.extend(["--extractor-retries", opts.extractor_retries.strip()])
    if opts.retry_sleep.strip():
        cmd.extend(["--retry-sleep", opts.retry_sleep.strip()])
    if opts.abort_on_unavailable_fragments:
        cmd.append("--abort-on-unavailable-fragments")
    if opts.keep_fragments:
        cmd.append("--keep-fragments")

    if opts.sleep_requests.strip():
        cmd.extend(["--sleep-requests", opts.sleep_requests.strip()])
    if opts.sleep_interval.strip():
        cmd.extend(["--sleep-interval", opts.sleep_interval.strip()])
        if opts.max_sleep_interval.strip():
            cmd.extend(["--max-sleep-interval", opts.max_sleep_interval.strip()])
    if opts.sleep_subtitles.strip():
        cmd.extend(["--sleep-subtitles", opts.sleep_subtitles.strip()])

    if opts.proxy.strip():
        cmd.extend(["--proxy", opts.proxy.strip()])
    if opts.geo_verification_proxy.strip():
        cmd.extend(["--geo-verification-proxy", opts.geo_verification_proxy.strip()])
    if opts.xff.strip():
        cmd.extend(["--xff", opts.xff.strip()])
    if opts.socket_timeout.strip():
        cmd.extend(["--socket-timeout", opts.socket_timeout.strip()])
    if opts.source_address.strip():
        cmd.extend(["--source-address", opts.source_address.strip()])
    if opts.ip_version == "ipv4":
        cmd.append("-4")
    elif opts.ip_version == "ipv6":
        cmd.append("-6")
    if opts.impersonate.strip():
        cmd.extend(["--impersonate", opts.impersonate.strip()])
    if opts.no_check_certificates:
        cmd.append("--no-check-certificates")
    if opts.legacy_server_connect:
        cmd.append("--legacy-server-connect")
    if opts.prefer_insecure:
        cmd.append("--prefer-insecure")
    for hdr in _split_lines(opts.add_headers):
        cmd.extend(["--add-headers", hdr])
    if twitch_target:
        tok = _normalize_twitch_oauth(opts.twitch_oauth_token)
        if tok:
            cmd.extend(["--add-headers", f"Authorization: OAuth {tok}"])

    if opts.cookies_from_browser != "none":
        spec = opts.cookies_from_browser.strip()
        if opts.cookies_browser_profile.strip():
            spec += f":{opts.cookies_browser_profile.strip()}"
        if opts.cookies_browser_container.strip():
            spec += f"::{opts.cookies_browser_container.strip()}"
        cmd.extend(["--cookies-from-browser", spec])
    if opts.cookies_file.strip():
        cmd.extend(["--cookies", opts.cookies_file.strip()])

    if opts.username.strip():
        cmd.extend(["-u", opts.username.strip()])
    if opts.password:
        cmd.extend(["-p", opts.password])
    if opts.twofactor.strip():
        cmd.extend(["-2", opts.twofactor.strip()])
    if opts.video_password:
        cmd.extend(["--video-password", opts.video_password])
    if opts.use_netrc:
        cmd.append("-n")
    if opts.netrc_location.strip():
        cmd.extend(["--netrc-location", opts.netrc_location.strip()])
    if opts.ap_mso.strip():
        cmd.extend(["--ap-mso", opts.ap_mso.strip()])
    if opts.ap_username.strip():
        cmd.extend(["--ap-username", opts.ap_username.strip()])
    if opts.ap_password:
        cmd.extend(["--ap-password", opts.ap_password])
    if opts.client_cert.strip():
        cmd.extend(["--client-certificate", opts.client_cert.strip()])
    if opts.client_cert_key.strip():
        cmd.extend(["--client-certificate-key", opts.client_cert_key.strip()])
    if opts.client_cert_password:
        cmd.extend(["--client-certificate-password", opts.client_cert_password])

    # --- Advanced & Tools ---
    ffmpeg = resolve_ffmpeg_executable(opts.ffmpeg_location)
    if ffmpeg:
        cmd.extend(["--ffmpeg-location", ffmpeg])
    if opts.js_runtime == "none":
        cmd.append("--no-js-runtimes")
    elif opts.js_runtime != "auto":
        rt = f"{opts.js_runtime}:{opts.js_runtime_path.strip()}" if opts.js_runtime_path.strip() else opts.js_runtime
        if opts.js_runtime != "deno":
            cmd.append("--no-js-runtimes")
        cmd.extend(["--js-runtimes", rt])
    if opts.remote_components != "none":
        cmd.extend(["--remote-components", opts.remote_components])
    if opts.downloader != "default":
        cmd.extend(["--downloader", opts.downloader])
    for dargs in _split_lines(opts.downloader_args):
        cmd.extend(["--downloader-args", dargs])
    for eargs in _split_lines(opts.extractor_args):
        cmd.extend(["--extractor-args", eargs])
    if twitch_target and opts.twitch_client_id.strip():
        cmd.extend(["--extractor-args", f"twitch:client_id={opts.twitch_client_id.strip()}"])
    if opts.use_extractors.strip():
        cmd.extend(["--use-extractors", opts.use_extractors.strip()])
    if opts.default_search != "default":
        cmd.extend(["--default-search", opts.default_search])
    if opts.ignore_dynamic_mpd:
        cmd.append("--ignore-dynamic-mpd")
    if opts.hls_split_discontinuity:
        cmd.append("--hls-split-discontinuity")
    if opts.compat_options.strip():
        cmd.extend(["--compat-options", opts.compat_options.strip()])
    if opts.config_locations.strip():
        cmd.extend(["--config-locations", opts.config_locations.strip()])
    if opts.ignore_config:
        cmd.append("--ignore-config")
    if opts.plugin_dirs.strip():
        cmd.extend(["--plugin-dirs", opts.plugin_dirs.strip()])
    if opts.cache_dir.strip():
        cmd.extend(["--cache-dir", opts.cache_dir.strip()])
    if opts.no_cache_dir:
        cmd.append("--no-cache-dir")

    if opts.ignore_errors:
        cmd.append("-i")
    if opts.abort_on_error:
        cmd.append("--abort-on-error")
    if opts.simulate:
        cmd.append("-s")
    if opts.skip_download:
        cmd.append("--skip-download")
    if opts.ignore_no_formats_error:
        cmd.append("--ignore-no-formats-error")
    if opts.mark_watched:
        cmd.append("--mark-watched")
    if opts.verbose:
        cmd.append("-v")
    if opts.no_warnings:
        cmd.append("--no-warnings")
    if opts.print_traffic:
        cmd.append("--print-traffic")
    if opts.dump_json:
        cmd.append("-j")
    for tpl in _split_lines(opts.print_templates):
        cmd.extend(["-O", tpl])
    for ptf in _split_lines(opts.print_to_file):
        parts = [p.strip() for p in ptf.split("|", 1)]
        if len(parts) == 2 and all(parts):
            cmd.extend(["--print-to-file", parts[0], parts[1]])
    if opts.load_info_json.strip():
        cmd.extend(["--load-info-json", opts.load_info_json.strip()])
    if opts.encoding.strip():
        cmd.extend(["--encoding", opts.encoding.strip()])

    extra = parse_extra_args(opts.extra_args)
    if extra:
        cmd.extend(extra)

    if for_execution:
        cmd.extend([
            "--newline",
            "--progress",
            "--color", "never",
            "--progress-template", _DOWNLOAD_TEMPLATE,
            "--progress-template", _POSTPROCESS_TEMPLATE,
        ])
        has_user_print = bool(_split_lines(opts.print_templates))
        if not (opts.simulate or opts.skip_download or opts.dump_json or has_user_print):
            cmd.extend(["--no-simulate", "--no-quiet", "--print", f"after_move:{PRINTED_FILE_PREFIX}%(filepath)s"])

    if urls:
        cmd.append("--")
        cmd.extend(urls)
    return cmd


def _quote_arg(arg: str, mask_secrets: bool = False) -> str:
    if mask_secrets:
        return '"***"'
    if not arg:
        return '""'
    needs_quote = any(c in arg for c in (' ', '\t', '"', '%', '&', '|', '<', '>', '(', ')', ';', ','))
    if not needs_quote:
        return arg
    escaped = arg.replace('"', '\\"')
    return f'"{escaped}"'


def format_command_preview(cmd: list[str], mask_secrets: bool = True) -> str:
    secret_flags = {"-p", "--password", "--video-password", "--ap-password", "--client-certificate-password"}
    out: list[str] = []
    mask_next = False
    for i, token in enumerate(cmd):
        if i == 0:
            name = Path(token).name if ("\\" in token or "/" in token) else token
            out.append(_quote_arg(name))
            continue
        if mask_next:
            out.append(_quote_arg(token, mask_secrets=mask_secrets))
            mask_next = False
            continue
        if (
            mask_secrets
            and i > 0
            and cmd[i - 1] in ("--add-header", "--add-headers")
            and token.lower().startswith("authorization:")
        ):
            out.append(_quote_arg("Authorization: ***"))
            continue
        if token in secret_flags:
            mask_next = True
        out.append(_quote_arg(token))
    return " ".join(out)


def _safe_int(val: str) -> int | None:
    if not val or val == "NA":
        return None
    try:
        return int(float(val))
    except ValueError:
        return None


def _safe_float(val: str) -> float | None:
    if not val or val == "NA":
        return None
    try:
        return float(val)
    except ValueError:
        return None


def format_bytes(num_bytes: float | int | None) -> str:
    if num_bytes is None or num_bytes < 0:
        return "—"
    units = ("B", "KiB", "MiB", "GiB", "TiB")
    value = float(num_bytes)
    for unit in units:
        if value < 1024.0 or unit == units[-1]:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024.0
    return "—"


def format_eta(seconds: float | int | None) -> str:
    if seconds is None or seconds < 0:
        return "--:--"
    total = int(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def parse_progress_line(line: str) -> dict | None:
    text = line.strip()
    if text.startswith(PROGRESS_DOWNLOAD_PREFIX):
        parts = text.split("|", 10)
        if len(parts) < 11:
            return None
        _, status, dl_s, tot_s, est_s, spd_s, eta_s, pct_s, pl_idx_s, pl_cnt_s, title = parts
        dl = _safe_int(dl_s)
        tot = _safe_int(tot_s) or _safe_int(est_s)
        spd = _safe_float(spd_s)
        eta = _safe_float(eta_s)
        pct: float | None = None
        if dl is not None and tot and tot > 0:
            pct = max(0.0, min(100.0, (dl / tot) * 100.0))
        elif pct_s and pct_s != "NA":
            m = re.search(r"([\d.]+)", pct_s)
            if m:
                pct = max(0.0, min(100.0, float(m.group(1))))
        return {
            "kind": "download",
            "status": status,
            "downloaded": dl,
            "total": tot,
            "speed": spd,
            "eta": eta,
            "percent": pct,
            "playlist_index": _safe_int(pl_idx_s),
            "playlist_count": _safe_int(pl_cnt_s),
            "title": "" if title == "NA" else title,
        }

    if text.startswith(PROGRESS_POSTPROCESS_PREFIX):
        parts = text.split("|", 3)
        if len(parts) < 4:
            return None
        _, status, pp, title = parts
        return {
            "kind": "postprocess",
            "status": status,
            "postprocessor": "" if pp == "NA" else pp,
            "title": "" if title == "NA" else title,
        }

    if text.startswith(PRINTED_FILE_PREFIX):
        path = text[len(PRINTED_FILE_PREFIX):].strip()
        if path and path != "NA":
            return {"kind": "file", "path": path}

    return None


_DEST_PATTERNS = (
    re.compile(r'^\[download\]\s+Destination:\s+(.+)$'),
    re.compile(r'^\[Merger\]\s+Merging formats into\s+"(.+)"$'),
    re.compile(r'^\[ExtractAudio\]\s+Destination:\s+(.+)$'),
    re.compile(r'^\[VideoRemuxer\]\s+Remuxing video from .+ to\s+"(.+)"$'),
    re.compile(r'^\[VideoConvertor\]\s+Converting video from .+ to\s+"(.+)"$'),
    re.compile(r'^\[download\]\s+(.+?)\s+has already been downloaded$'),
)


def extract_destination_path(line: str) -> str | None:
    text = line.strip()
    if text.startswith(PRINTED_FILE_PREFIX):
        path = text[len(PRINTED_FILE_PREFIX):].strip()
        return path if path and path != "NA" else None
    for pat in _DEST_PATTERNS:
        m = pat.match(text)
        if m:
            return m.group(1).strip().strip('"')
    return None
