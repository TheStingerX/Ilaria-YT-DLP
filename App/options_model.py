"""Complete configuration dataclass and presets for Ilaria YT-DLP."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
import json
from pathlib import Path
from typing import Any

from PySide6.QtCore import QStandardPaths


def default_download_dir() -> str:
    loc = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    if loc:
        return str(Path(loc))
    return str(Path.home() / "Downloads")


SPONSORBLOCK_CATEGORIES: tuple[tuple[str, str, bool], ...] = (
    ("sponsor", "Sponsor / Paid promotion", True),
    ("intro", "Intro / Opening animation", True),
    ("outro", "Outro / Endcards & credits", True),
    ("selfpromo", "Self-promotion / Merch / Subscribe", True),
    ("preview", "Preview / Recap", True),
    ("filler", "Filler / Off-topic tangent", True),
    ("interaction", "Interaction reminder (Like / Subscribe)", True),
    ("music_offtopic", "Music: non-music section", True),
    ("hook", "Hook / Cold open or greeting", True),
    ("poi_highlight", "Highlight / Point of interest (chapter only)", False),
    ("chapter", "SponsorBlock chapter (chapter only)", False),
)


AUDIO_QUALITY_CHOICES: tuple[tuple[str, str], ...] = (
    ("Best VBR (0 — ~245 kbps)", "0"),
    ("320 kbps (CBR — Max)", "320K"),
    ("256 kbps (CBR — Very High)", "256K"),
    ("192 kbps (CBR — High)", "192K"),
    ("High VBR (2 — ~190 kbps)", "2"),
    ("160 kbps (CBR — Standard)", "160K"),
    ("Standard VBR (5 — ~130 kbps)", "5"),
    ("128 kbps (CBR — Compact)", "128K"),
    ("96 kbps (CBR — Low)", "96K"),
    ("64 kbps (CBR — Voice)", "64K"),
    ("Lowest VBR (10 — Smallest)", "10"),
)


def default_sponsorblock_categories() -> dict[str, str]:
    return {cat: "ignore" for cat, _, _ in SPONSORBLOCK_CATEGORIES}


@dataclass
class DownloadOptions:
    # --- Tab 1: General & Formats ---
    output_dir: str = field(default_factory=default_download_dir)
    mode: str = "video_audio"  # video_audio | audio_only | video_only | custom | preset_alias
    preset_alias: str = ""  # "", mp4, mkv, mp3, aac, sleep
    max_resolution: str = "best"  # best, 4320, 2160, 1440, 1080, 720, 480, 360, 240, worst
    max_fps: str = "any"  # any, 60, 30
    video_codec: str = "auto"  # auto, h264, vp9, av01, h265
    audio_codec: str = "aac"  # auto, aac, opus, mp3, flac, vorbis
    merge_output_format: str = "mp4"  # auto, mp4, mkv, webm, mov, avi, flv
    custom_format: str = ""
    format_sort: str = ""
    format_sort_force: bool = False
    format_sort_reset: bool = False
    prefer_free_formats: bool = False
    video_multistreams: bool = False
    audio_multistreams: bool = False
    check_formats: str = "default"  # default, check, check_all, no_check

    # --- Tab 2: Audio & Post-Processing ---
    extract_audio: bool = False
    audio_format: str = "mp3"  # best, mp3, m4a, aac, flac, wav, opus, vorbis, alac
    audio_quality: str = "0"
    remux_video: str = "mp4"
    recode_video: str = ""
    embed_metadata: bool = False
    embed_thumbnail: bool = False
    embed_chapters: bool = False
    embed_subs: bool = False
    embed_info_json: bool = False
    xattrs: bool = False
    split_chapters: bool = False
    remove_chapters: str = ""  # multi-line regex
    force_keyframes_at_cuts: bool = False
    convert_thumbnails: str = "none"  # none, jpg, png, webp
    keep_video: bool = False
    no_post_overwrites: bool = False
    fixup: str = "detect_or_warn"  # detect_or_warn, warn, never, force
    concat_playlist: str = "multi_video"  # multi_video, always, never
    parse_metadata: str = ""  # multi-line [WHEN:]FROM:TO
    replace_in_metadata: str = ""  # multi-line [WHEN:]FIELDS | REGEX | REPLACE
    postprocessor_args: str = ""  # multi-line NAME:ARGS
    use_postprocessor: str = ""  # multi-line NAME[:ARGS]
    exec_cmd: str = ""  # multi-line [WHEN:]CMD

    # --- Tab 3: Subtitles, Thumbnails & Files ---
    write_subs: bool = False
    write_auto_subs: bool = False
    sub_langs: str = "en"
    sub_format: str = "best"
    convert_subs: str = "none"  # none, srt, ass, vtt, lrc
    write_thumbnail: bool = False
    write_all_thumbnails: bool = False
    write_description: bool = False
    write_info_json: bool = False
    clean_info_json: bool = True
    write_comments: bool = False
    write_playlist_metafiles: bool = True
    internet_shortcut: str = "none"  # none, auto, url, webloc, desktop
    output_template: str = "%(title)s [%(id)s].%(ext)s"
    temp_dir: str = ""
    subtitle_dir: str = ""
    thumbnail_dir: str = ""
    output_na_placeholder: str = "NA"
    restrict_filenames: bool = False
    windows_filenames: bool = False
    trim_filenames: int = 0
    overwrite_mode: str = "default"  # default, no_overwrites, force_overwrites
    continue_dl: bool = True
    use_part: bool = True
    mtime: bool = False

    # --- Tab 4: Playlist, Filters & Cuts ---
    playlist_mode: str = "auto"  # auto, single, playlist
    playlist_items: str = ""
    max_downloads: int = 0
    skip_playlist_after_errors: int = 0
    playlist_random: bool = False
    lazy_playlist: bool = False
    flat_playlist: bool = False
    use_download_archive: bool = False
    download_archive_path: str = ""
    break_on_existing: bool = False
    break_per_input: bool = False
    force_write_archive: bool = False
    date_exact: str = ""
    date_after: str = ""
    date_before: str = ""
    min_filesize: str = ""
    max_filesize: str = ""
    age_limit: int = 0
    match_filters: str = ""  # multi-line
    break_match_filters: str = ""  # multi-line
    download_sections: str = ""  # multi-line
    live_from_start: bool = False
    wait_for_video: str = ""
    hls_use_mpegts: str = "auto"  # auto, on, off

    # --- Tab 5: SponsorBlock ---
    sponsorblock_mode: str = "off"  # off, custom, remove_default, mark_all, no_sponsorblock
    sponsorblock_categories: dict[str, str] = field(default_factory=default_sponsorblock_categories)
    sponsorblock_chapter_title: str = ""
    sponsorblock_api: str = ""

    # --- Tab 6: Network, Cookies & Auth ---
    concurrent_fragments: int = 1
    limit_rate: str = ""
    throttled_rate: str = ""
    http_chunk_size: str = ""
    buffer_size: str = ""
    no_resize_buffer: bool = False
    retries: str = "10"
    fragment_retries: str = "10"
    file_access_retries: str = "3"
    extractor_retries: str = "3"
    retry_sleep: str = ""
    abort_on_unavailable_fragments: bool = False
    keep_fragments: bool = False
    sleep_requests: str = ""
    sleep_interval: str = ""
    max_sleep_interval: str = ""
    sleep_subtitles: str = ""
    proxy: str = ""
    geo_verification_proxy: str = ""
    xff: str = ""
    socket_timeout: str = ""
    source_address: str = ""
    ip_version: str = "auto"  # auto, ipv4, ipv6
    impersonate: str = ""
    no_check_certificates: bool = False
    legacy_server_connect: bool = False
    prefer_insecure: bool = False
    add_headers: str = ""  # multi-line Header: Value
    cookies_from_browser: str = "none"  # none, chrome, edge, firefox, brave, opera, vivaldi, chromium, safari, whale
    cookies_browser_profile: str = ""
    cookies_browser_container: str = ""
    cookies_file: str = ""
    username: str = ""
    password: str = ""
    twofactor: str = ""
    video_password: str = ""
    use_netrc: bool = False
    netrc_location: str = ""
    ap_mso: str = ""
    ap_username: str = ""
    ap_password: str = ""
    client_cert: str = ""
    client_cert_key: str = ""
    client_cert_password: str = ""
    twitch_oauth_token: str = ""
    twitch_client_id: str = ""
    twitch_download_chat: bool = False

    # --- Tab 7: Advanced, Tools & CLI ---
    ytdlp_path: str = ""
    ffmpeg_location: str = ""
    js_runtime: str = "auto"  # auto, deno, node, bun, quickjs, none
    js_runtime_path: str = ""
    remote_components: str = "none"  # none, ejs:github, ejs:npm
    downloader: str = "default"  # default, native, aria2c, ffmpeg, curl, wget, axel, httpie
    downloader_args: str = ""  # multi-line NAME:ARGS
    extractor_args: str = ""  # multi-line IE_KEY:ARGS
    use_extractors: str = ""
    default_search: str = "default"  # default, auto, auto_warning, ytsearch, ytsearch5, ytsearch10, scsearch, error
    ignore_dynamic_mpd: bool = False
    hls_split_discontinuity: bool = False
    compat_options: str = ""
    config_locations: str = ""
    ignore_config: bool = False
    plugin_dirs: str = ""
    cache_dir: str = ""
    no_cache_dir: bool = False
    ignore_errors: bool = False
    abort_on_error: bool = False
    simulate: bool = False
    skip_download: bool = False
    ignore_no_formats_error: bool = False
    mark_watched: bool = False
    verbose: bool = False
    no_warnings: bool = False
    print_traffic: bool = False
    dump_json: bool = False
    print_templates: str = ""  # multi-line [WHEN:]TEMPLATE
    print_to_file: str = ""  # multi-line TEMPLATE | FILE
    load_info_json: str = ""
    encoding: str = ""
    extra_args: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> "DownloadOptions":
        if not raw:
            return cls()
        valid_names = {f.name for f in fields(cls)}
        filtered: dict[str, Any] = {}
        for key, value in raw.items():
            if key not in valid_names:
                continue
            if key == "sponsorblock_categories":
                merged = default_sponsorblock_categories()
                if isinstance(value, dict):
                    for cat, mode in value.items():
                        if cat in merged and mode in ("ignore", "mark", "remove"):
                            if cat in ("poi_highlight", "chapter") and mode == "remove":
                                mode = "mark"
                            merged[cat] = mode
                filtered[key] = merged
            else:
                filtered[key] = value
        return cls(**filtered)

    def copy(self) -> "DownloadOptions":
        return self.from_dict(self.to_dict())


BUILTIN_PRESETS: dict[str, dict[str, Any]] = {
    "Best Quality (MP4)": {
        "mode": "video_audio",
        "max_resolution": "best",
        "max_fps": "any",
        "video_codec": "auto",
        "audio_codec": "aac",
        "merge_output_format": "mp4",
        "remux_video": "mp4",
        "extract_audio": False,
        "embed_metadata": True,
        "embed_chapters": True,
    },
    "Compatible MP4 1080p (H.264 + AAC)": {
        "mode": "video_audio",
        "max_resolution": "1080",
        "max_fps": "any",
        "video_codec": "h264",
        "audio_codec": "aac",
        "merge_output_format": "mp4",
        "remux_video": "mp4",
        "extract_audio": False,
        "embed_metadata": True,
    },
    "4K Maximum (MKV)": {
        "mode": "video_audio",
        "max_resolution": "2160",
        "max_fps": "any",
        "video_codec": "auto",
        "audio_codec": "auto",
        "merge_output_format": "mkv",
        "remux_video": "",
        "extract_audio": False,
        "embed_metadata": True,
        "embed_chapters": True,
        "embed_subs": True,
    },
    "High-Quality MP3 Audio (Cover + Tags)": {
        "mode": "audio_only",
        "audio_codec": "auto",
        "merge_output_format": "auto",
        "remux_video": "",
        "extract_audio": True,
        "audio_format": "mp3",
        "audio_quality": "0",
        "embed_thumbnail": True,
        "embed_metadata": True,
    },
    "Lossless FLAC Audio": {
        "mode": "audio_only",
        "audio_codec": "auto",
        "merge_output_format": "auto",
        "remux_video": "",
        "extract_audio": True,
        "audio_format": "flac",
        "audio_quality": "0",
        "embed_thumbnail": True,
        "embed_metadata": True,
    },
    "Full Archive (Subs + Info + SponsorBlock)": {
        "mode": "video_audio",
        "max_resolution": "best",
        "audio_codec": "auto",
        "merge_output_format": "mkv",
        "remux_video": "",
        "extract_audio": False,
        "write_subs": True,
        "sub_langs": "en",
        "embed_subs": True,
        "embed_thumbnail": True,
        "embed_metadata": True,
        "embed_chapters": True,
        "write_info_json": True,
        "write_description": True,
        "sponsorblock_mode": "mark_all",
    },
    "Twitch VOD Fast (MP4, 8 Fragments)": {
        "mode": "video_audio",
        "max_resolution": "best",
        "max_fps": "any",
        "video_codec": "auto",
        "audio_codec": "aac",
        "merge_output_format": "mp4",
        "remux_video": "mp4",
        "extract_audio": False,
        "concurrent_fragments": 8,
        "embed_metadata": True,
        "embed_chapters": True,
    },
    "Twitch Live Recorder (Safe MPEG-TS)": {
        "mode": "video_audio",
        "max_resolution": "best",
        "max_fps": "any",
        "video_codec": "auto",
        "audio_codec": "auto",
        "merge_output_format": "auto",
        "remux_video": "",
        "extract_audio": False,
        "hls_use_mpegts": "on",
        "wait_for_video": "15-60",
        "retries": "infinite",
        "fragment_retries": "infinite",
    },
}


def apply_preset_patch(base: DownloadOptions, patch: dict[str, Any]) -> DownloadOptions:
    """Apply a built-in preset patch onto a fresh DownloadOptions keeping user paths/tools."""
    fresh = DownloadOptions(
        output_dir=base.output_dir,
        ytdlp_path=base.ytdlp_path,
        ffmpeg_location=base.ffmpeg_location,
        output_template=base.output_template,
        cookies_from_browser=base.cookies_from_browser,
        cookies_browser_profile=base.cookies_browser_profile,
        cookies_browser_container=base.cookies_browser_container,
        cookies_file=base.cookies_file,
        twitch_oauth_token=base.twitch_oauth_token,
        twitch_client_id=base.twitch_client_id,
    )
    merged = fresh.to_dict()
    merged.update(patch)
    return DownloadOptions.from_dict(merged)


def list_user_presets(presets_dir: Path) -> list[str]:
    if not presets_dir.is_dir():
        return []
    return sorted(p.stem for p in presets_dir.glob("*.json") if p.is_file())


def save_user_preset(presets_dir: Path, name: str, opts: DownloadOptions) -> Path:
    presets_dir.mkdir(parents=True, exist_ok=True)
    safe = "".join(c for c in name.strip() if c not in '\\/:*?"<>|').strip() or "Preset"
    target = presets_dir / f"{safe}.json"
    target.write_text(json.dumps(opts.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return target


def load_user_preset(presets_dir: Path, name: str) -> DownloadOptions:
    target = presets_dir / f"{name}.json"
    data = json.loads(target.read_text(encoding="utf-8"))
    return DownloadOptions.from_dict(data)
