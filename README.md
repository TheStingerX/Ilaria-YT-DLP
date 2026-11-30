# Ilaria YT-DLP

> **Latest Release:** [`v3.0`](https://github.com/TheStingerX/Ilaria-YT-DLP/releases/tag/v3) · **Direct Portable Download (Windows x64):** [`Ilaria-YT-DLP v3.zip`](https://huggingface.co/TheStinger/Ilaria-YT-DLP/resolve/main/Ilaria-YT-DLP%20v3.zip?download=true) · **Hugging Face Mirror:** [TheStinger/Ilaria-YT-DLP](https://huggingface.co/TheStinger/Ilaria-YT-DLP) · **All Releases:** [GitHub Releases](https://github.com/TheStingerX/Ilaria-YT-DLP/releases)

A comprehensive, English-language **PySide6** desktop GUI for **[yt-dlp](https://github.com/yt-dlp/yt-dlp)**, designed in the dark-lavender visual language of the **Ilaria AI** desktop suite (`Ilaria-VC`, `Ilaria Audio Upscaler`, `Ilaria Dataset Studio`).

Ilaria YT-DLP exposes almost every `yt-dlp` capability through a structured 8-tab interface while keeping everyday downloads effortless: pasting a link automatically queues and previews it in milliseconds, video downloads default to **Video + Audio (Best)** in **MP4** (`--merge-output-format mp4`, `--remux-video mp4`, `-S acodec:aac`), and switching to **Audio Only** adapts the UI to show dedicated audio formats and explicit CBR/VBR bitrate controls.

---

## Highlights at a Glance

- **Zero-friction URL queue & instant media preview**: paste one or multiple links (or drop `.txt` batch lists) to queue them automatically; a two-stage probe shows instant oEmbed metadata & cover art (~0.3 s) while full `yt-dlp -J` stream extraction runs asynchronously in the background without blocking the UI — including a live **`Max:` original resolution badge** (`Max: 8K`, `Max: 4K`, `Max: 1080p`, etc., with `W×H` & FPS on hover).
- **Smart Single-Video Protection**: pasting a single video link carrying `?list=...` (such as YouTube Radio/Mix `list=RD...` URLs) downloads **only that video/audio** via `--no-playlist`, while dedicated playlists, albums, channels, and Twitch `/videos`, `/clips`, `/collections` archives still fetch the full list automatically.
- **First-class Twitch Support**: dedicated presets (`Twitch VOD Fast`, `Twitch Live Recorder`), domain-scoped & auto-masked **Twitch OAuth (`auth-token`)** and **`twitch:client_id`** override for sub-only/ad-free VODs, **`.rechat.json` chat replay**, and smart channel/clip/collection URL detection.
- **MP4 by default, adaptive Audio Only mode**: launches cleanly in **Video + Audio (Best)** targeting **MP4**; selecting **Audio Only** hides all video container/codec controls, syncs with Tab 2 extraction settings, exposes explicit CBR bitrates (`320K`–`64K`) and VBR quality presets (`0`–`10`), and guarantees `-x` with zero video flags.
- **Interactive Format, Subtitle & Chapter Picker**: visually inspect every probed video/audio/combined stream (resolution, FPS, codec, bitrate, filesize), subtitle track, auto-caption language, and video chapter to populate `-f`, `--sub-langs`, and `--download-sections`.
- **Granular SponsorBlock integration**: choose `Ignore`, `Mark chapter`, or `Remove segment` per category across all 11 official SponsorBlock categories, plus quick presets, custom chapter title templates, and custom API endpoints.
- **Full power-user CLI parity**: post-processing hooks (`--ppa`, `--parse-metadata`, `--replace-in-metadata`, `--exec`), browser/file cookies, `--impersonate` target detection, anti-rate-limit sleep intervals, external downloaders (`aria2c`, `ffmpeg`, `curl`, etc.), JS runtime selection (`deno`, `node`, `bun`, `quickjs`), raw extra arguments, and a real-time **Live CLI Command Preview** with automatic secret masking.
- **Built-in & custom JSON presets**: switch instantly between 8 curated profiles (including dedicated **Twitch VOD Fast** and **Twitch Live Recorder** presets) or save/import/export your own portable `.json` configurations.
- **Clean Windows process management**: animated progress bar, live speed/ETA metrics, safe process-tree cancellation (`taskkill /T /F`), colorized console output, and a completed downloads history with one-click file opening and Windows Explorer reveal.

---

## Installation & Quick Start

### Option A — Portable All-in-One Windows Bundle (`v3.0`, Hugging Face)

Designed for zero-setup portability on Windows 10 / 11 (x64) — works even if Python, FFmpeg, or `yt-dlp` are not installed on the system.

- **Direct Download (`v3.0`):** **[`Ilaria-YT-DLP v3.zip`](https://huggingface.co/TheStinger/Ilaria-YT-DLP/resolve/main/Ilaria-YT-DLP%20v3.zip?download=true)**
- **Browse Mirrors & Releases:** [Hugging Face (`TheStinger/Ilaria-YT-DLP`)](https://huggingface.co/TheStinger/Ilaria-YT-DLP) · [GitHub Releases](https://github.com/TheStingerX/Ilaria-YT-DLP/releases)

**Pre-bundled components inside the v3.0 portable archive:**
- **Embeddable Python `3.10.11` + PySide6-Essentials `6.12.0`** (`App\runtime\`)
- **`yt-dlp.exe` `2026.11.23`** (`App\bin\yt-dlp.exe`)
- **`ffmpeg.exe` & `ffprobe.exe`** (`N-128251-g6d1bfd7609`, yt-dlp win64-gpl build, `App\bin\`)
- **`deno.exe` `2.9.8`** JavaScript runtime for YouTube EJS challenges (`App\bin\deno.exe`)
- **Single-instance native Windows launcher** (`Ilaria YT-DLP.exe`)

**How to run:**
1. Download and extract **`Ilaria-YT-DLP v3.zip`** to any folder.
2. Double-click **`Ilaria YT-DLP.exe`** (or run `App\Start Ilaria YT-DLP.cmd`).
3. Keep `yt-dlp` up to date anytime from **Advanced & CLI -> Update yt-dlp** (`stable`, `nightly`, or `master`).

---

### Option B — From Source (GitHub)

**Prerequisites:**
- **Windows 10 / 11 (x64)**
- **Python 3.10+** (checked in `PATH`)
- **FFmpeg** (required for merging MP4 streams, extracting audio, subtitles/thumbnails embedding, SponsorBlock removal, and section cuts) and **Deno** (recommended for YouTube JS signature challenges):
  ```powershell
  winget install yt-dlp.FFmpeg
  winget install DenoLand.Deno
  ```

**Setup & Launch:**
1. Download or clone the repository and extract it if downloaded as a ZIP.
2. Run **`App\Setup.cmd`**:
   - Creates `App\.venv`
   - Installs `PySide6-Essentials>=6.7.0` and `yt-dlp[default]` from `App\requirements.txt`
   - Automatically compiles **`Ilaria YT-DLP.exe`** from `App\Launcher.cs` using the built-in .NET C# compiler (`csc.exe`)
3. Double-click **`Ilaria YT-DLP.exe`** (or run `App\Start Ilaria YT-DLP.cmd`).

> **Executable discovery order:** At startup and runtime, the app checks `App\bin\` first (for the portable bundle), then `App\.venv\Scripts\`, and finally system `PATH`, while prepending `App\bin\` to child subprocess environments when present. Any field in **Advanced & CLI** can also override these paths manually.

---

## Complete Feature Guide

### Header Badges & Preset Toolbar
- **Live Tool Status Badges**: automatically checks and displays detected `yt-dlp` version, `FFmpeg` availability, and active JavaScript runtime (`deno`, `node`, `bun`, `quickjs`).
- **Preset Bar**:
  - Select from 8 built-in presets or `[Custom]` user profiles saved under `App\presets\`.
  - **Apply preset**, **Save preset…**, **Import JSON…**, **Export JSON…**, and **Reset defaults**.
- **Global Action Bar**: smooth progress bar, live transfer speed/ETA badge, **Simulate (`-s`)** for dry-run command verification, **Cancel** (clean process-tree stop), and **Start Download**.

### Left Panel — URL Queue & Instant Media Preview
- **Instant Auto-Add & Auto-Analyze**: pasting a link into the URL bar (`Ctrl+V`, context-menu Paste, or clicking **Paste**) immediately appends it to the queue, clears the input box, selects it, and triggers background analysis.
- **Multi-URL & Batch Support**: paste newline-separated URL lists, drag and drop links or `.txt` files onto the window, or use **Import .txt** / **Export .txt**.
- **Non-blocking Two-Stage Media Inspector**:
  - **Stage 1 (oEmbed Quick Preview)**: populates title, author/uploader, thumbnail artwork, and `Preview` badge in fractions of a second for YouTube, Vimeo, SoundCloud, and TikTok URLs.
  - **Stage 2 (Full `yt-dlp -J` Probe)**: populates exact stream counts, duration, live/playlist status, codecs, subtitle languages, chapters, and the **`Max:` original video resolution badge** (showing full `W×H` & FPS details on hover) asynchronously while keeping all UI controls responsive (cached per URL and superseding cleanly if another URL is selected or removed).
- **Formats / subs / chapters… (`FormatPickerDialog`)**:
  - **Video + Audio**: pick separate video-only and audio-only streams to compose an exact `<video_id>+<audio_id>` selector, or pick a single stream.
  - **Combined / Pre-muxed**: inspect single-file progressive streams.
  - **Subtitles**: select manual subtitles and auto-captions (`en`, `it`, etc.) to populate `--sub-langs`.
  - **Chapters**: select specific chapters to populate `--download-sections`.

---

### Tab 1 — General & Formats
- **Output Folder (`-P`)**: browse or open your destination directory (defaults to Windows Downloads).
- **Download Mode (`-f` / `-t`)**:
  - **Video + Audio (Best)** *(default at startup)*: `bv*+ba/b` with automatic resolution/FPS bounds, preferring **AAC** audio and merging/remuxing into **MP4**.
  - **Audio Only**: hides video resolution, FPS, video codec, merge container, and multistream controls; shows synchronized **Audio output format (`-x --audio-format`)** (`mp3`, `m4a`, `flac`, `wav`, `opus`, `aac`, `vorbis`, `alac`, `best`) and **Audio quality & bitrate (`--audio-quality`)** (`Best VBR 0`, `320 kbps CBR`, `256 kbps CBR`, `192 kbps CBR`, `High VBR 2`, `160 kbps CBR`, `Standard VBR 5`, `128 kbps CBR`, `96 kbps CBR`, `64 kbps CBR`, `Lowest VBR 10`); suppresses all video remux/recode flags.
  - **Video Only (Muted)**: `bv*` video stream only.
  - **Custom format (`-f`)**: manual format expression (auto-filled by Format Picker).
  - **yt-dlp Preset Alias (`-t`)**: quick aliases `mp4`, `mkv`, `mp3`, `aac`, `sleep`.
- **Format Constraints & Sorting**: Max resolution (`Best` up to `8K / 4320p`, down to `240p` and `Worst`), Max FPS (`Any`, `60`, `30`), Preferred Video Codec (`Automatic`, `H.264`, `VP9`, `AV1`, `H.265`), Preferred Audio Codec (`Automatic`, `AAC`, `Opus`, `MP3`, `FLAC`, `Vorbis`), Merge Container (`mp4`, `mkv`, `webm`, `mov`, `avi`, `flv`), Check downloadable formats (`--check-formats`, `--check-all-formats`, `--no-check-formats`), custom `-S` sort expression, `--format-sort-force`, `--format-sort-reset`, `--prefer-free-formats`, `--video-multistreams`, and `--audio-multistreams`.

### Tab 2 — Audio & PP (Audio & Post-Processing)
- **Audio Extraction (`-x`)**: synced bidirectionally with Tab 1 when Audio Only is active; non-editable bitrate & VBR dropdown (`--audio-quality`) and codec selector (`--audio-format`).
- **Remux, Re-encode & Fixup**: `--remux-video` (default `mp4` for videos), `--recode-video`, `--convert-thumbnails` (`jpg`, `png`, `webp`), `--fixup` (`detect_or_warn`, `warn`, `never`, `force`), `--concat-playlist` (`multi_video`, `always`, `never`), `-k / --keep-video`, and `--no-post-overwrites`.
- **Embed Into Media File**: toggles for `--embed-metadata`, `--embed-thumbnail`, `--embed-chapters`, `--embed-subs`, `--embed-info-json` (MKV/MKA), and `--xattrs`.
- **Chapters & Cuts**: `--split-chapters`, `--force-keyframes-at-cuts`, and regex-based `--remove-chapters`.
- **Power Post-Processing & Hooks**: multi-line editors for `--parse-metadata`, `--replace-in-metadata` (`FIELDS | REGEX | REPLACE`), `--ppa NAME:ARGS` (FFmpeg arguments), `--use-postprocessor NAME[:ARGS]`, and `--exec [WHEN:]CMD`.

### Tab 3 — Subs & Files (Subtitles, Thumbnails & Files)
- **Subtitles**: `--write-subs`, `--write-auto-subs`, quick language fill chips (`en`, `en.*`, `en,it`, `all`, `all,-live_chat`, `rechat`), `--sub-format`, and `--convert-subs` (`srt`, `ass`, `vtt`, `lrc`).
- **Thumbnails, Disk Metadata & Shortcuts**: `--write-thumbnail`, `--write-all-thumbnails`, `--write-description`, `--write-info-json`, `--clean-info-json`, `--write-comments`, `--write-playlist-metafiles`, and internet shortcuts (`--write-link`, `.url`, `.webloc`, `.desktop`).
- **Output Template (`-o`) & Secondary Paths (`-P`)**: preset filename layouts, clickable placeholder token chips (`%(title)s`, `%(id)s`, `%(uploader)s`, `%(channel)s`, `%(upload_date)s`, `%(playlist_index)03d`, `%(playlist_title)s`, `%(resolution)s`, `%(ext)s`), plus optional separate directories for `-P temp:`, `-P subtitle:`, and `-P thumbnail:`.
- **Filename & Transfer Hygiene**: overwrite policy (`Default`, `-w / --no-overwrites`, `--force-overwrites`), `--trim-filenames`, `--output-na-placeholder`, `--restrict-filenames` (ASCII-only), `--windows-filenames`, `-c / --continue`, `--part`, and `--mtime`.

### Tab 4 — Playlist & Filters
- **Playlist Controls**: **Smart Auto** (automatically emits `--no-playlist` on single-video URLs with `?list=...` such as YouTube Mix/Radio links while preserving full downloads on dedicated playlist, album, set, channel, or Twitch `/videos`, `/clips`, `/collections` URLs) vs `--no-playlist` vs `--yes-playlist`, item ranges `-I` (e.g. `1:5,8,-3::2`), `--max-downloads`, `--skip-playlist-after-errors`, `--playlist-random`, `--lazy-playlist`, and `--flat-playlist`.
- **Download Archive**: `--download-archive FILE` duplicate tracker with `--break-on-existing`, `--break-per-input`, and `--force-write-archive`.
- **Video Filters**: `--date`, `--dateafter`, `--datebefore`, `--min-filesize`, `--max-filesize`, `--age-limit`, multi-line `--match-filters`, and `--break-match-filters`.
- **Time Sections & Livestreams**: interactive `From` / `To` clip range builder + `*from-url` chip for `--download-sections`, plus `--wait-for-video`, `--hls-use-mpegts`, and `--live-from-start`.

### Tab 5 — SponsorBlock
- **Modes**: `Off`, `Custom per category`, `Mark all categories as chapters`, `Remove default categories (all,-filler)`, and `Explicitly disable (--no-sponsorblock)`.
- **Quick Actions**: **Mark all**, **Remove all (no filler)**, **Sponsor only**, and **Reset**.
- **All 11 Official Categories**: `sponsor`, `intro`, `outro`, `selfpromo`, `preview`, `filler`, `interaction`, `music_offtopic`, `hook`, plus chapter-only categories `poi_highlight` and `chapter` (guarded against invalid segment removal).
- **Customization**: `--sponsorblock-chapter-title` and custom `--sponsorblock-api` server URL.

### Tab 6 — Network & Auth
- **Speed, Fragments & Retries**: concurrent fragments `-N` (1–32), rate limiting `-r`, `--throttled-rate`, `--http-chunk-size`, `--buffer-size`, `--no-resize-buffer`, granular retry counts (`-R`, fragment, file access, extractor), `--retry-sleep` backoff expressions, `--abort-on-unavailable-fragments`, and `--keep-fragments`.
- **Anti-Rate-Limit Sleep**: `--sleep-requests`, `--sleep-interval`, `--max-sleep-interval`, and `--sleep-subtitles`.
- **Proxy, IP & Browser Impersonation**: `--proxy`, `--geo-verification-proxy`, `--xff`, `--socket-timeout`, `--source-address`, force `-4` / `-6`, TLS switches (`--no-check-certificates`, `--legacy-server-connect`, `--prefer-insecure`), multi-line `--add-headers`, and `--impersonate` with live **Detect targets** support (`--list-impersonate-targets`).
- **Twitch (VODs, Clips, Live & Sub-Only)**: dedicated **Twitch OAuth Token** (`auth-token` cookie sent scoped exclusively as `Authorization: OAuth <token>` on `twitch.tv` URLs and auto-masked in live CLI previews), optional **`twitch:client_id`** GraphQL override, and a one-click toggle to save Twitch VOD chat logs (`rechat` / `.rechat.json`).
- **Cookies & Authentication**: `--cookies-from-browser` (`chrome`, `edge`, `firefox`, `brave`, `opera`, `vivaldi`, `chromium`, `safari`, `whale`) with optional profile & Firefox container, Netscape `--cookies` file picker, username/password/2FA/video password fields with reveal toggles, `.netrc` support, Adobe Pass MSO fields, and client certificate options (`--client-certificate*`).

### Tab 7 — Advanced & CLI
- **Executables & JS Runtimes**: custom `yt-dlp` and `FFmpeg` locators, built-in **Update yt-dlp** (`stable`, `nightly`, `master`), **Clear cache** (`--rm-cache-dir`), JS runtime selector (`Auto`, `Deno`, `Node.js`, `Bun`, `QuickJS`, `Disable`), custom runtime path, and `--remote-components` (`ejs:github`, `ejs:npm`).
- **Downloaders, Extractors & Config**: `--downloader` (`default`, `native`, `aria2c`, `ffmpeg`, `curl`, `wget`, `axel`, `httpie`), multi-line `--downloader-args`, multi-line `--extractor-args`, `--default-search`, `--use-extractors`, `--compat-options`, `--config-locations`, `--plugin-dirs`, `--cache-dir`, `--encoding`, `--ignore-dynamic-mpd`, `--hls-split-discontinuity`, `--ignore-config`, and `--no-cache-dir`.
- **Simulation, Printing & Debug**: `-i / --ignore-errors`, `--abort-on-error`, `-s / --simulate`, `--skip-download`, `--ignore-no-formats-error`, `--mark-watched`, `-v / --verbose`, `--no-warnings`, `--print-traffic`, `-j / --dump-json`, `--load-info-json`, `-O / --print`, `--print-to-file`, and raw extra CLI arguments.
- **Live CLI Command Preview**: real-time formatted command reflecting every active GUI control with passwords masked (`***`) and one-click **Copy command**.

### Tab 8 — Log & History
- **Colorized Console Output**: severity-highlighted real-time stream (`accent`, `ok`, `warning`, `error`), `Auto-scroll` toggle, **Copy log**, **Export…** `.txt`, and **Clear**.
- **Completed Downloads History**: clickable list of saved output paths with double-click / **Open file** and **Show in Explorer**.

---

## Built-in Presets

All 8 built-in presets preserve your configured output folder, tool paths, cookie settings, and Twitch tokens while updating format and post-processing options:

| Preset | Mode | Video / Container | Audio / Quality | Extras |
| :--- | :--- | :--- | :--- | :--- |
| **Best Quality (MP4)** *(startup default)* | `video_audio` | Best resolution & FPS -> **MP4** (`merge` + `remux`) | Prefers `aac` | Embeds metadata & chapters |
| **Compatible MP4 1080p (H.264 + AAC)** | `video_audio` | `<=1080p`, prefers `h264` -> **MP4** | Prefers `aac` | Embeds metadata |
| **4K Maximum (MKV)** | `video_audio` | `<=2160p` -> **MKV** | Best native audio | Embeds metadata, chapters & subtitles |
| **High-Quality MP3 Audio (Cover + Tags)** | `audio_only` | Extracted (`-x`), video container flags suppressed | **MP3**, VBR `0` (~245 kbps) | Embeds cover art & metadata tags |
| **Lossless FLAC Audio** | `audio_only` | Extracted (`-x`), video container flags suppressed | **FLAC** lossless | Embeds cover art & metadata tags |
| **Full Archive (Subs + Info + SponsorBlock)** | `video_audio` | Best resolution -> **MKV** | Best native audio | Subtitles (`en`), embedded cover/metadata/chapters/subs, `.info.json`, `.description`, SponsorBlock mark-all |
| **Twitch VOD Fast (MP4, 8 Fragments)** | `video_audio` | Best resolution -> **MP4** (`merge` + `remux`) | Prefers `aac` | `8` concurrent HLS fragments (`-N 8`), embeds metadata & chapters |
| **Twitch Live Recorder (Safe MPEG-TS)** | `video_audio` | Live HLS `.ts` stream (crash/stop safe) | Native stream audio | `--hls-use-mpegts`, `--wait-for-video 15-60`, infinite retries |

---

## Project Structure

```text
Ilaria YT-DLP/
├── Ilaria YT-DLP.exe              # Single-instance Windows native launcher (compiled from App\Launcher.cs)
├── LICENSE                        # The Unlicense (matching yt-dlp)
├── THIRD_PARTY_LICENSES.txt       # Notices for Python, PySide6-Essentials, yt-dlp, FFmpeg, Deno
├── README.md
└── App/
    ├── Launcher.cs                # C# WinForms single-instance launcher (checks runtime\ then .venv\)
    ├── Setup.cmd                  # Creates .venv, installs requirements, compiles Ilaria YT-DLP.exe
    ├── Start Ilaria YT-DLP.cmd    # Batch fallback launcher
    ├── requirements.txt           # PySide6-Essentials>=6.7.0, yt-dlp[default]
    ├── studio.py                  # Main PySide6 window, presets, lifecycle, tray/settings sync
    ├── theme.py                   # Dark-lavender theme helpers, Switch widget, badges, cards
    ├── options_model.py           # DownloadOptions dataclass, built-in & custom JSON presets
    ├── command_builder.py         # Pure CLI builder, executable discovery, progress/dest parsers
    ├── workers.py                 # ToolCheckWorker, 2-stage ProbeWorker, DownloadWorker, UtilityWorker
    ├── format_picker.py           # Interactive Video/Audio/Combined/Subtitle/Chapter dialog
    ├── assets/
    │   ├── icon.png
    │   ├── icon.ico
    │   ├── chevron.png
    │   └── style.qss
    ├── tabs/
    │   ├── queue_panel.py         # URL queue, auto-paste, ThumbnailBox, Media Preview card
    │   ├── tab_basic.py           # Tab 1: General & Formats (adaptive Video / Audio Only UI)
    │   ├── tab_audio_pp.py        # Tab 2: Audio & Post-Processing
    │   ├── tab_subs_meta.py       # Tab 3: Subtitles, Thumbnails & Files
    │   ├── tab_playlist.py        # Tab 4: Playlist, Filters & Cuts
    │   ├── tab_sponsorblock.py    # Tab 5: SponsorBlock
    │   ├── tab_network.py         # Tab 6: Network, Cookies & Auth
    │   ├── tab_advanced.py        # Tab 7: Advanced, Tools & Live CLI Preview
    │   └── tab_console.py         # Tab 8: Colorized Console Output & Completed History
    ├── tests/
    │   └── test_suite.py          # Unit, yt-dlp CLI parsing, anti-deadlock, real probe & GUI tests
    ├── runtime/                   # (Portable Hugging Face build only) Embeddable Python + PySide6-Essentials
    └── bin/                       # (Portable Hugging Face build only) yt-dlp.exe, ffmpeg.exe, ffprobe.exe, deno.exe
```

---

## Development, Testing & Building the Launcher

Run the 15-test automated suite (covers command construction, MP4 defaults, Audio Only safety guards, bundled binary discovery, smart auto playlist/`--no-playlist` protection, original max resolution parsing, Twitch OAuth/`twitch:client_id`/`rechat` domain scoping and masking, real `yt-dlp` CLI validation across all 8 presets and flags, anti-deadlock pipe draining, live YouTube probe, and PySide6 GUI/layout checks):

```powershell
App\.venv\Scripts\python.exe App\tests\test_suite.py
```

Rebuild **`Ilaria YT-DLP.exe`** from `App\Launcher.cs` using Windows' built-in C# compiler:

```powershell
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /target:winexe /optimize+ /win32icon:"App\assets\icon.ico" /out:"Ilaria YT-DLP.exe" /r:System.Windows.Forms.dll "App\Launcher.cs"
```

---

## Release History

- **[v3.0](https://github.com/TheStingerX/Ilaria-YT-DLP/releases/tag/v3)** — Dedicated **Twitch** support (`Twitch VOD Fast` and `Twitch Live Recorder` presets, domain-scoped & auto-masked Twitch OAuth `auth-token` and `twitch:client_id`, `.rechat.json` chat replay + `rechat` subtitle chip, smart Twitch channel/clip/collection detection, 15/15 isolated tests).
- **[v2.0](https://github.com/TheStingerX/Ilaria-YT-DLP/releases/tag/v2)** — Added original **`Max:`** resolution badge in **Media Preview** (`W×H` & FPS tooltip) and **Smart Auto** `--no-playlist` protection for single-video YouTube Mix / `?list=RD...` URLs.
- **[v1.0](https://github.com/TheStingerX/Ilaria-YT-DLP/releases)** — Initial public release of **Ilaria YT-DLP** with full 8-tab GUI, instant two-stage preview, Format/Subtitle/Chapter picker, MP4 default, adaptive Audio Only bitrate controls, SponsorBlock, 6 presets, and portable Windows runtime bundle.

---

## License & Third-Party Notices

**Ilaria YT-DLP** is released into the public domain under **[The Unlicense](LICENSE)** — the exact same license used by **[yt-dlp](https://github.com/yt-dlp/yt-dlp)**.

The all-in-one portable distribution (and recommended runtime installations) includes or relies on the following third-party software components, detailed in [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt):

| Component | Purpose | License |
| :--- | :--- | :--- |
| **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** | Core media downloader & extractor | The Unlicense |
| **[FFmpeg / FFprobe](https://github.com/yt-dlp/FFmpeg-Builds)** | Stream muxing, remuxing, audio extraction, cutting | GNU GPL v3.0 |
| **[Deno](https://github.com/denoland/deno)** | JavaScript runtime for YouTube EJS challenges | MIT License |
| **[Python (Windows Embeddable)](https://www.python.org/)** | Portable Python 3.10 runtime | PSF License v2 |
| **[PySide6-Essentials / Qt 6](https://pypi.org/project/PySide6-Essentials/)** | Cross-platform desktop GUI framework | GNU LGPL v3.0 |
