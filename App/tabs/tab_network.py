"""Tab 6: Network, Cookies & Authentication."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QWidget,
)

from options_model import DownloadOptions
from theme import configure_combo, make_button, make_label, make_scroll_tab, make_subcard, make_switch_row


class NetworkAuthTab(QWidget):
    changed = Signal()
    detect_impersonate_requested = Signal()

    def __init__(self, compact: bool = False, parent=None):
        super().__init__(parent)
        self._loading = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, _content, layout = make_scroll_tab(compact)
        outer.addWidget(scroll)

        # --- Speed, Fragments & Retries ---
        spd_card, spd_lay = make_subcard("Speed, Fragments & Retries")
        spd_grid = QGridLayout()
        spd_grid.setHorizontalSpacing(12)
        spd_grid.setVerticalSpacing(8)
        spd_grid.setColumnStretch(0, 1)
        spd_grid.setColumnStretch(1, 1)
        spd_grid.setColumnStretch(2, 1)

        spd_grid.addWidget(make_label("Concurrent fragments (-N)", "muted"), 0, 0)
        self.concurrent_fragments = QSpinBox()
        self.concurrent_fragments.setRange(1, 32)
        self.concurrent_fragments.setToolTip("-N / --concurrent-fragments (DASH/HLS)")
        self.concurrent_fragments.valueChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.concurrent_fragments, 1, 0)

        spd_grid.addWidget(make_label("Rate limit (-r)", "muted"), 0, 1)
        self.limit_rate = QLineEdit()
        self.limit_rate.setPlaceholderText("e.g. 2M or 500K")
        self.limit_rate.setToolTip("-r / --limit-rate RATE")
        self.limit_rate.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.limit_rate, 1, 1)

        spd_grid.addWidget(make_label("Throttled rate (--throttled-rate)", "muted"), 0, 2)
        self.throttled_rate = QLineEdit()
        self.throttled_rate.setPlaceholderText("e.g. 100K")
        self.throttled_rate.setToolTip("--throttled-rate RATE")
        self.throttled_rate.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.throttled_rate, 1, 2)

        spd_grid.addWidget(make_label("HTTP Chunk Size", "muted"), 2, 0)
        self.http_chunk_size = QLineEdit()
        self.http_chunk_size.setPlaceholderText("e.g. 10M")
        self.http_chunk_size.setToolTip("--http-chunk-size SIZE")
        self.http_chunk_size.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.http_chunk_size, 3, 0)

        spd_grid.addWidget(make_label("Buffer Size", "muted"), 2, 1)
        self.buffer_size = QLineEdit()
        self.buffer_size.setPlaceholderText("Default: 1024 (e.g. 16K)")
        self.buffer_size.setToolTip("--buffer-size SIZE")
        self.buffer_size.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.buffer_size, 3, 1)

        spd_grid.addWidget(make_label("Retries (-R / --retries)", "muted"), 2, 2)
        self.retries = QLineEdit()
        self.retries.setPlaceholderText("10 or infinite")
        self.retries.setToolTip("-R / --retries")
        self.retries.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.retries, 3, 2)

        spd_grid.addWidget(make_label("Fragment retries", "muted"), 4, 0)
        self.fragment_retries = QLineEdit()
        self.fragment_retries.setPlaceholderText("10 or infinite")
        self.fragment_retries.setToolTip("--fragment-retries")
        self.fragment_retries.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.fragment_retries, 5, 0)

        spd_grid.addWidget(make_label("File access retries", "muted"), 4, 1)
        self.file_access_retries = QLineEdit()
        self.file_access_retries.setPlaceholderText("3 or infinite")
        self.file_access_retries.setToolTip("--file-access-retries")
        self.file_access_retries.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.file_access_retries, 5, 1)

        spd_grid.addWidget(make_label("Extractor retries", "muted"), 4, 2)
        self.extractor_retries = QLineEdit()
        self.extractor_retries.setPlaceholderText("3 or infinite")
        self.extractor_retries.setToolTip("--extractor-retries")
        self.extractor_retries.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.extractor_retries, 5, 2)

        spd_grid.addWidget(make_label("Retry sleep (--retry-sleep)", "muted"), 6, 0, 1, 2)
        self.retry_sleep = QLineEdit()
        self.retry_sleep.setPlaceholderText("e.g. exp=1:20 or linear=1::2")
        self.retry_sleep.setToolTip("--retry-sleep [TYPE:]EXPR")
        self.retry_sleep.textChanged.connect(self._emit_changed)
        spd_grid.addWidget(self.retry_sleep, 7, 0, 1, 2)
        spd_lay.addLayout(spd_grid)

        for title, sub, attr, tip in (
            ("Do not resize buffer (--no-resize-buffer)", "Disable automatic download buffer resizing.", "no_resize_buffer", "--no-resize-buffer"),
            ("Abort on unavailable fragments", "Abort download if a DASH/HLS fragment is missing.", "abort_on_unavailable_fragments", "--abort-on-unavailable-fragments"),
            ("Keep fragments on disk (--keep-fragments)", "Retain downloaded fragments after merging finishes.", "keep_fragments", "--keep-fragments"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            spd_lay.addWidget(row)
        layout.addWidget(spd_card)

        # --- Sleep Delays ---
        slp_card, slp_lay = make_subcard("Delays & Anti-Rate-Limit (Sleep)")
        slp_grid = QGridLayout()
        slp_grid.setHorizontalSpacing(10)
        slp_grid.setVerticalSpacing(6)
        for col, (lbl_txt, attr, tip) in enumerate((
            ("Sleep requests (s)", "sleep_requests", "--sleep-requests SECONDS"),
            ("Min sleep (s)", "sleep_interval", "--sleep-interval SECONDS"),
            ("Max sleep (s)", "max_sleep_interval", "--max-sleep-interval SECONDS (requires Min sleep)"),
            ("Sleep subtitles (s)", "sleep_subtitles", "--sleep-subtitles SECONDS"),
        )):
            slp_grid.setColumnStretch(col, 1)
            slp_grid.addWidget(make_label(lbl_txt, "muted"), 0, col)
            edit = QLineEdit()
            edit.setPlaceholderText("e.g. 5")
            edit.setToolTip(tip)
            edit.textChanged.connect(self._emit_changed)
            setattr(self, attr, edit)
            slp_grid.addWidget(edit, 1, col)
        slp_lay.addLayout(slp_grid)
        layout.addWidget(slp_card)

        # --- Proxy, IP, Impersonation & Headers ---
        net_card, net_lay = make_subcard("Proxy, IP, Browser Impersonation & HTTP Headers")
        net_grid = QGridLayout()
        net_grid.setHorizontalSpacing(12)
        net_grid.setVerticalSpacing(8)
        net_grid.setColumnStretch(0, 1)
        net_grid.setColumnStretch(1, 1)

        net_grid.addWidget(make_label("Proxy (--proxy)", "muted"), 0, 0)
        self.proxy = QLineEdit()
        self.proxy.setPlaceholderText("http://127.0.0.1:8080 or socks5://...")
        self.proxy.setToolTip("--proxy URL")
        self.proxy.textChanged.connect(self._emit_changed)
        net_grid.addWidget(self.proxy, 1, 0)

        net_grid.addWidget(make_label("Geo-Verification Proxy", "muted"), 0, 1)
        self.geo_verification_proxy = QLineEdit()
        self.geo_verification_proxy.setPlaceholderText("Proxy used only to verify IP for geo-restricted sites")
        self.geo_verification_proxy.setToolTip("--geo-verification-proxy URL")
        self.geo_verification_proxy.textChanged.connect(self._emit_changed)
        net_grid.addWidget(self.geo_verification_proxy, 1, 1)

        net_grid.addWidget(make_label("X-Forwarded-For (--xff)", "muted"), 2, 0)
        self.xff = QLineEdit()
        self.xff.setPlaceholderText("default | never | US | IT | CIDR")
        self.xff.setToolTip("--xff VALUE")
        self.xff.textChanged.connect(self._emit_changed)
        net_grid.addWidget(self.xff, 3, 0)

        net_grid.addWidget(make_label("Socket Timeout (seconds)", "muted"), 2, 1)
        self.socket_timeout = QLineEdit()
        self.socket_timeout.setPlaceholderText("e.g. 30")
        self.socket_timeout.setToolTip("--socket-timeout SECONDS")
        self.socket_timeout.textChanged.connect(self._emit_changed)
        net_grid.addWidget(self.socket_timeout, 3, 1)

        net_grid.addWidget(make_label("Source IP address (--source-address)", "muted"), 4, 0)
        self.source_address = QLineEdit()
        self.source_address.setPlaceholderText("Optional")
        self.source_address.setToolTip("--source-address IP")
        self.source_address.textChanged.connect(self._emit_changed)
        net_grid.addWidget(self.source_address, 5, 0)

        net_grid.addWidget(make_label("IP Version", "muted"), 4, 1)
        self.ip_version = configure_combo(QComboBox())
        self.ip_version.addItem("Automatic", "auto")
        self.ip_version.addItem("Force IPv4 (-4)", "ipv4")
        self.ip_version.addItem("Force IPv6 (-6)", "ipv6")
        self.ip_version.setToolTip("-4 / -6")
        self.ip_version.currentIndexChanged.connect(self._emit_changed)
        net_grid.addWidget(self.ip_version, 5, 1)
        net_lay.addLayout(net_grid)

        imp_row = QHBoxLayout()
        imp_row.setSpacing(8)
        imp_row.addWidget(make_label("Impersonate (--impersonate)", "muted"))
        self.impersonate = configure_combo(QComboBox())
        self.impersonate.setEditable(True)
        for t in ("", "chrome", "chrome-131:windows-10", "edge", "firefox", "safari"):
            self.impersonate.addItem(t)
        self.impersonate.setToolTip("--impersonate CLIENT[:OS]")
        self.impersonate.currentTextChanged.connect(self._emit_changed)
        imp_row.addWidget(self.impersonate, 1)
        self.detect_imp_btn = make_button("Detect targets", self.detect_impersonate_requested.emit)
        imp_row.addWidget(self.detect_imp_btn)
        net_lay.addLayout(imp_row)

        for title, sub, attr, tip in (
            ("Skip HTTPS certificate check (--no-check-certificates)", "Suppress SSL/TLS certificate validation.", "no_check_certificates", "--no-check-certificates"),
            ("Legacy server connect (--legacy-server-connect)", "Allow HTTPS connections to servers lacking RFC 5746 renegotiation.", "legacy_server_connect", "--legacy-server-connect"),
            ("Prefer insecure HTTP (--prefer-insecure)", "Use unencrypted HTTP to fetch video info when available.", "prefer_insecure", "--prefer-insecure"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            net_lay.addWidget(row)

        net_lay.addWidget(make_label("Custom HTTP Headers (--add-headers FIELD:VALUE, one per line)", "muted"))
        self.add_headers = QPlainTextEdit()
        self.add_headers.setObjectName("mono")
        self.add_headers.setMaximumHeight(64)
        self.add_headers.setPlaceholderText("e.g.\nReferer: https://example.com\nAccept-Language: en-US")
        self.add_headers.textChanged.connect(self._emit_changed)
        net_lay.addWidget(self.add_headers)
        layout.addWidget(net_card)

        # --- Cookies ---
        ck_card, ck_lay = make_subcard("Cookies")
        ck_grid = QGridLayout()
        ck_grid.setHorizontalSpacing(10)
        ck_grid.setVerticalSpacing(8)
        ck_grid.setColumnStretch(0, 1)
        ck_grid.setColumnStretch(1, 1)
        ck_grid.setColumnStretch(2, 1)

        ck_grid.addWidget(make_label("From Browser (--cookies-from-browser)", "muted"), 0, 0)
        self.cookies_from_browser = configure_combo(QComboBox())
        for br in ("none", "chrome", "edge", "firefox", "brave", "opera", "vivaldi", "chromium", "safari", "whale"):
            self.cookies_from_browser.addItem("None" if br == "none" else br.capitalize(), br)
        self.cookies_from_browser.setToolTip("--cookies-from-browser BROWSER")
        self.cookies_from_browser.currentIndexChanged.connect(self._emit_changed)
        ck_grid.addWidget(self.cookies_from_browser, 1, 0)

        ck_grid.addWidget(make_label("Browser profile (opt.)", "muted"), 0, 1)
        self.cookies_browser_profile = QLineEdit()
        self.cookies_browser_profile.setPlaceholderText("e.g. Default or Profile 1")
        self.cookies_browser_profile.textChanged.connect(self._emit_changed)
        ck_grid.addWidget(self.cookies_browser_profile, 1, 1)

        ck_grid.addWidget(make_label("Firefox container (opt.)", "muted"), 0, 2)
        self.cookies_browser_container = QLineEdit()
        self.cookies_browser_container.setPlaceholderText("e.g. none")
        self.cookies_browser_container.textChanged.connect(self._emit_changed)
        ck_grid.addWidget(self.cookies_browser_container, 1, 2)
        ck_lay.addLayout(ck_grid)

        ck_file_row = QHBoxLayout()
        ck_file_row.addWidget(make_label("Cookies file (--cookies)", "muted"))
        self.cookies_file = QLineEdit()
        self.cookies_file.setPlaceholderText("Netscape-format cookies.txt file")
        self.cookies_file.setToolTip("--cookies FILE")
        self.cookies_file.textChanged.connect(self._emit_changed)
        ck_file_row.addWidget(self.cookies_file, 1)
        ck_file_row.addWidget(make_button("Browse…", self._pick_cookies))
        ck_lay.addLayout(ck_file_row)
        layout.addWidget(ck_card)

        # --- Twitch Support ---
        tw_card, tw_lay = make_subcard("Twitch (VODs, Clips, Live & Sub-Only)")
        tw_grid = QGridLayout()
        tw_grid.setHorizontalSpacing(12)
        tw_grid.setVerticalSpacing(8)
        tw_grid.setColumnStretch(0, 1)
        tw_grid.setColumnStretch(1, 1)

        tw_grid.addWidget(make_label("Twitch OAuth Token (auth-token)", "muted"), 0, 0)
        self.twitch_oauth_token = self._secret_field(tw_grid, 1, 0)
        self.twitch_oauth_token.setPlaceholderText("30-char Twitch auth-token cookie (auto-masked)")
        self.twitch_oauth_token.setToolTip(
            "Sent as 'Authorization: OAuth <token>' ONLY on twitch.tv URLs (unlocks sub-only VODs & ad-free streams)"
        )

        tw_grid.addWidget(make_label("Twitch Client-ID (twitch:client_id)", "muted"), 0, 1)
        self.twitch_client_id = QLineEdit()
        self.twitch_client_id.setPlaceholderText("Optional custom GraphQL Client-ID")
        self.twitch_client_id.setToolTip("--extractor-args twitch:client_id=VALUE (ONLY sent on twitch.tv URLs)")
        self.twitch_client_id.textChanged.connect(self._emit_changed)
        tw_grid.addWidget(self.twitch_client_id, 1, 1)
        tw_lay.addLayout(tw_grid)

        row_chat, self.twitch_download_chat = make_switch_row(
            "Download Twitch VOD chat replay (rechat)",
            "Save Twitch VOD chat logs as a .rechat.json sidecar file (only applies to twitch.tv URLs).",
            tooltip="--write-subs --sub-langs rechat",
        )
        self.twitch_download_chat.toggled.connect(self._emit_changed)
        tw_lay.addWidget(row_chat)

        tw_lay.addWidget(make_label(
            "Tip: Browser cookies above also unlock Twitch sub-only VODs. Select 'Twitch VOD Fast' or "
            "'Twitch Live Recorder' in the top Preset bar for one-click Twitch configurations.",
            "muted",
            word_wrap=True,
        ))
        layout.addWidget(tw_card)

        # --- Authentication & Certificates ---
        auth_card, auth_lay = make_subcard("Account Authentication, .netrc, Adobe Pass & Client Certificates")
        auth_grid = QGridLayout()
        auth_grid.setHorizontalSpacing(10)
        auth_grid.setVerticalSpacing(8)
        auth_grid.setColumnStretch(0, 1)
        auth_grid.setColumnStretch(1, 1)

        auth_grid.addWidget(make_label("Username (-u)", "muted"), 0, 0)
        self.username = QLineEdit()
        self.username.textChanged.connect(self._emit_changed)
        auth_grid.addWidget(self.username, 1, 0)

        auth_grid.addWidget(make_label("Password (-p)", "muted"), 0, 1)
        self.password = self._secret_field(auth_grid, 1, 1)

        auth_grid.addWidget(make_label("Two-factor code (-2)", "muted"), 2, 0)
        self.twofactor = QLineEdit()
        self.twofactor.textChanged.connect(self._emit_changed)
        auth_grid.addWidget(self.twofactor, 3, 0)

        auth_grid.addWidget(make_label("Video password (--video-password)", "muted"), 2, 1)
        self.video_password = self._secret_field(auth_grid, 3, 1)

        auth_grid.addWidget(make_label("Adobe Pass MSO (--ap-mso)", "muted"), 4, 0)
        self.ap_mso = QLineEdit()
        self.ap_mso.textChanged.connect(self._emit_changed)
        auth_grid.addWidget(self.ap_mso, 5, 0)

        auth_grid.addWidget(make_label("Adobe Pass Username (--ap-username)", "muted"), 4, 1)
        self.ap_username = QLineEdit()
        self.ap_username.textChanged.connect(self._emit_changed)
        auth_grid.addWidget(self.ap_username, 5, 1)

        auth_grid.addWidget(make_label("Adobe Pass Password (--ap-password)", "muted"), 6, 0)
        self.ap_password = self._secret_field(auth_grid, 7, 0)

        auth_grid.addWidget(make_label(".netrc path (--netrc-location)", "muted"), 6, 1)
        self.netrc_location = QLineEdit()
        self.netrc_location.textChanged.connect(self._emit_changed)
        auth_grid.addWidget(self.netrc_location, 7, 1)

        auth_grid.addWidget(make_label("Client certificate PEM", "muted"), 8, 0)
        self.client_cert = QLineEdit()
        self.client_cert.setToolTip("--client-certificate CERTFILE")
        self.client_cert.textChanged.connect(self._emit_changed)
        auth_grid.addWidget(self.client_cert, 9, 0)

        auth_grid.addWidget(make_label("Certificate key (--client-certificate-key)", "muted"), 8, 1)
        self.client_cert_key = QLineEdit()
        self.client_cert_key.textChanged.connect(self._emit_changed)
        auth_grid.addWidget(self.client_cert_key, 9, 1)

        auth_grid.addWidget(make_label("Certificate password", "muted"), 10, 0)
        self.client_cert_password = self._secret_field(auth_grid, 11, 0)
        auth_lay.addLayout(auth_grid)

        row_netrc, self.use_netrc = make_switch_row(
            "Use .netrc authentication (-n)",
            "Read login credentials from your .netrc file.",
            tooltip="-n / --netrc",
        )
        self.use_netrc.toggled.connect(self._emit_changed)
        auth_lay.addWidget(row_netrc)
        layout.addWidget(auth_card)
        layout.addStretch()

    def _secret_field(self, grid: QGridLayout, row: int, col: int) -> QLineEdit:
        box = QHBoxLayout()
        box.setSpacing(4)
        edit = QLineEdit()
        edit.setEchoMode(QLineEdit.EchoMode.Password)
        edit.textChanged.connect(self._emit_changed)
        btn = make_button("Show", None, "chip")
        btn.setCheckable(True)
        btn.toggled.connect(
            lambda show, e=edit, b=btn: (
                e.setEchoMode(QLineEdit.EchoMode.Normal if show else QLineEdit.EchoMode.Password),
                b.setText("Hide" if show else "Show"),
            )
        )
        box.addWidget(edit, 1)
        box.addWidget(btn)
        grid.addLayout(box, row, col)
        return edit

    def _emit_changed(self, *_args):
        if not self._loading:
            self.changed.emit()

    def _pick_cookies(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select cookies.txt File", self.cookies_file.text().strip(),
            "Cookie files (*.txt);;All files (*)",
        )
        if path:
            self.cookies_file.setText(path)

    def populate_impersonate_targets(self, targets: list[str]) -> None:
        current = self.impersonate.currentText()
        self.impersonate.blockSignals(True)
        try:
            self.impersonate.clear()
            self.impersonate.addItem("")
            for t in targets:
                self.impersonate.addItem(t)
            self.impersonate.setCurrentText(current)
        finally:
            self.impersonate.blockSignals(False)

    def load_options(self, opts: DownloadOptions) -> None:
        self._loading = True
        try:
            self.concurrent_fragments.setValue(opts.concurrent_fragments)
            self.limit_rate.setText(opts.limit_rate)
            self.throttled_rate.setText(opts.throttled_rate)
            self.http_chunk_size.setText(opts.http_chunk_size)
            self.buffer_size.setText(opts.buffer_size)
            self.no_resize_buffer.setChecked(opts.no_resize_buffer)
            self.retries.setText(opts.retries)
            self.fragment_retries.setText(opts.fragment_retries)
            self.file_access_retries.setText(opts.file_access_retries)
            self.extractor_retries.setText(opts.extractor_retries)
            self.retry_sleep.setText(opts.retry_sleep)
            self.abort_on_unavailable_fragments.setChecked(opts.abort_on_unavailable_fragments)
            self.keep_fragments.setChecked(opts.keep_fragments)
            self.sleep_requests.setText(opts.sleep_requests)
            self.sleep_interval.setText(opts.sleep_interval)
            self.max_sleep_interval.setText(opts.max_sleep_interval)
            self.sleep_subtitles.setText(opts.sleep_subtitles)
            self.proxy.setText(opts.proxy)
            self.geo_verification_proxy.setText(opts.geo_verification_proxy)
            self.xff.setText(opts.xff)
            self.socket_timeout.setText(opts.socket_timeout)
            self.source_address.setText(opts.source_address)
            self.ip_version.setCurrentIndex(max(0, self.ip_version.findData(opts.ip_version)))
            self.impersonate.setCurrentText(opts.impersonate)
            self.no_check_certificates.setChecked(opts.no_check_certificates)
            self.legacy_server_connect.setChecked(opts.legacy_server_connect)
            self.prefer_insecure.setChecked(opts.prefer_insecure)
            self.add_headers.setPlainText(opts.add_headers)
            self.cookies_from_browser.setCurrentIndex(max(0, self.cookies_from_browser.findData(opts.cookies_from_browser)))
            self.cookies_browser_profile.setText(opts.cookies_browser_profile)
            self.cookies_browser_container.setText(opts.cookies_browser_container)
            self.cookies_file.setText(opts.cookies_file)
            self.username.setText(opts.username)
            self.password.setText(opts.password)
            self.twofactor.setText(opts.twofactor)
            self.video_password.setText(opts.video_password)
            self.use_netrc.setChecked(opts.use_netrc)
            self.netrc_location.setText(opts.netrc_location)
            self.ap_mso.setText(opts.ap_mso)
            self.ap_username.setText(opts.ap_username)
            self.ap_password.setText(opts.ap_password)
            self.client_cert.setText(opts.client_cert)
            self.client_cert_key.setText(opts.client_cert_key)
            self.client_cert_password.setText(opts.client_cert_password)
            self.twitch_oauth_token.setText(opts.twitch_oauth_token)
            self.twitch_client_id.setText(opts.twitch_client_id)
            self.twitch_download_chat.setChecked(opts.twitch_download_chat)
        finally:
            self._loading = False

    def save_options(self, opts: DownloadOptions) -> None:
        opts.concurrent_fragments = self.concurrent_fragments.value()
        opts.limit_rate = self.limit_rate.text().strip()
        opts.throttled_rate = self.throttled_rate.text().strip()
        opts.http_chunk_size = self.http_chunk_size.text().strip()
        opts.buffer_size = self.buffer_size.text().strip()
        opts.no_resize_buffer = self.no_resize_buffer.isChecked()
        opts.retries = self.retries.text().strip() or "10"
        opts.fragment_retries = self.fragment_retries.text().strip() or "10"
        opts.file_access_retries = self.file_access_retries.text().strip() or "3"
        opts.extractor_retries = self.extractor_retries.text().strip() or "3"
        opts.retry_sleep = self.retry_sleep.text().strip()
        opts.abort_on_unavailable_fragments = self.abort_on_unavailable_fragments.isChecked()
        opts.keep_fragments = self.keep_fragments.isChecked()
        opts.sleep_requests = self.sleep_requests.text().strip()
        opts.sleep_interval = self.sleep_interval.text().strip()
        opts.max_sleep_interval = self.max_sleep_interval.text().strip()
        opts.sleep_subtitles = self.sleep_subtitles.text().strip()
        opts.proxy = self.proxy.text().strip()
        opts.geo_verification_proxy = self.geo_verification_proxy.text().strip()
        opts.xff = self.xff.text().strip()
        opts.socket_timeout = self.socket_timeout.text().strip()
        opts.source_address = self.source_address.text().strip()
        opts.ip_version = self.ip_version.currentData()
        opts.impersonate = self.impersonate.currentText().strip()
        opts.no_check_certificates = self.no_check_certificates.isChecked()
        opts.legacy_server_connect = self.legacy_server_connect.isChecked()
        opts.prefer_insecure = self.prefer_insecure.isChecked()
        opts.add_headers = self.add_headers.toPlainText().strip()
        opts.cookies_from_browser = self.cookies_from_browser.currentData()
        opts.cookies_browser_profile = self.cookies_browser_profile.text().strip()
        opts.cookies_browser_container = self.cookies_browser_container.text().strip()
        opts.cookies_file = self.cookies_file.text().strip()
        opts.username = self.username.text().strip()
        opts.password = self.password.text()
        opts.twofactor = self.twofactor.text().strip()
        opts.video_password = self.video_password.text()
        opts.use_netrc = self.use_netrc.isChecked()
        opts.netrc_location = self.netrc_location.text().strip()
        opts.ap_mso = self.ap_mso.text().strip()
        opts.ap_username = self.ap_username.text().strip()
        opts.ap_password = self.ap_password.text()
        opts.client_cert = self.client_cert.text().strip()
        opts.client_cert_key = self.client_cert_key.text().strip()
        opts.client_cert_password = self.client_cert_password.text()
        opts.twitch_oauth_token = self.twitch_oauth_token.text().strip()
        opts.twitch_client_id = self.twitch_client_id.text().strip()
        opts.twitch_download_chat = self.twitch_download_chat.isChecked()
