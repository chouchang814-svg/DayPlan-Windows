"""V2.11 设置对话框 - WebDAV + 主题 + 快捷键(V2.7 baseline 精简到 4 个快捷键)"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QKeySequence
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFrame, QMessageBox, QGroupBox, QComboBox, QKeySequenceEdit, QSlider,
    QCheckBox, QSpinBox, QScrollArea, QWidget
)

from .. import responsive
from ..responsive import S, F
from ..storage import load_settings, save_settings
from ..sync import WebDAVClient
from .. import (
    theme_mode, set_theme_mode, load_user_prefs, save_user_prefs,
    load_shortcuts, save_shortcuts,
    load_floating_opacity, save_floating_opacity, reset_floating,
    load_notify_pref, save_notify_pref,
    NOTIFY_SOUND_DEFAULT, NOTIFY_FLASH_DEFAULT, NOTIFY_SOUND_FREQ_DEFAULT,
)
from ..shortcuts_config import (
    SHORTCUTS_CONFIG, get_default_key, get_action_label,
    check_conflicts as check_shortcut_conflicts,
)


# 常见服务预设
PRESETS = [
    ("", "— 自定义 —"),
    ("https://dav.jianguoyun.com/dav/DayPlan/", "🌰 坚果云"),
    ("https://example.com/dav/DayPlan/", "📝 Nextcloud/自建"),
]


class SettingsDialog(QDialog):
    """设置对话框 - 当前只配 WebDAV 同步"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsDialog")
        self.setWindowTitle("⚙️ DayPlan 设置")
        # V2.7 baseline: 设置框能根据主窗口大小缩放,不再固定 480
        self.setMinimumSize(S(440), S(500))
        self.setModal(True)
        # 让 dialog 能 resize
        from PySide6.QtWidgets import QSizePolicy
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._settings = load_settings()
        self._user_prefs = load_user_prefs()
        self._build()
        self._load()

    def _build(self):
        # V2.7 baseline: 用 QScrollArea 包裹所有内容,设置框能随主窗口大小缩放而不被截断
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        scroll = QScrollArea(self)
        scroll.setObjectName("SettingsScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # V2.7 baseline: 不显示边框,看起来跟普通 layout 一样
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll, 1)

        # 内容容器
        content_widget = QWidget()
        scroll.setWidget(content_widget)
        root = QVBoxLayout(content_widget)
        root.setContentsMargins(S(20), S(16), S(20), S(16))
        root.setSpacing(S(14))

        # 标题
        title = QLabel("⚙️ 设置")
        title.setFont(F(16, QFont.Weight.Bold))
        root.addWidget(title)

        # ===== V2.8 主题分组 =====
        theme_box = QGroupBox("🎨 主题外观")
        theme_box.setObjectName("ThemeBox")
        theme_layout = QVBoxLayout(theme_box)
        theme_layout.setSpacing(8)

        theme_hint = QLabel(
            "选择明亮或暗夜模式,切换立即生效。"
        )
        theme_hint.setStyleSheet("color: #607D8B; font-size: 11px;")
        theme_hint.setWordWrap(True)
        theme_layout.addWidget(theme_hint)

        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("主题:"))
        self.cmb_theme = QComboBox()
        self.cmb_theme.addItem("☀️  明亮模式", "light")
        self.cmb_theme.addItem("🌙  暗夜模式", "dark")
        theme_row.addWidget(self.cmb_theme, 1)
        theme_layout.addLayout(theme_row)

        # 主题预览说明
        preview = QLabel("💡 暗夜模式:深色底+亮文字,适合夜间或长时间使用")
        preview.setStyleSheet("color: #78909C; font-size: 11px; padding: 4px 0;")
        theme_layout.addWidget(preview)

        root.addWidget(theme_box)

        # ===== V3.1 隐私安全分组 =====
        sec_box = QGroupBox("🔒 隐私安全")
        sec_box.setObjectName("SecurityBox")
        sec_layout = QVBoxLayout(sec_box)
        sec_layout.setSpacing(8)

        sec_hint = QLabel(
            "为 DayPlan 设置密码,防止别人看你的计划。"
            "忘密码只能重置(会清空所有数据)。"
        )
        sec_hint.setStyleSheet("color: #607D8B; font-size: 11px;")
        sec_hint.setWordWrap(True)
        sec_layout.addWidget(sec_hint)

        # 启用密码 + 状态显示
        row_pw = QHBoxLayout()
        row_pw.setSpacing(8)
        self.lbl_pw_status = QLabel()
        self.lbl_pw_status.setStyleSheet("color: #1976D2; font-weight: 700;")
        row_pw.addWidget(self.lbl_pw_status, 1)

        self.btn_set_pw = QPushButton()
        self.btn_set_pw.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_set_pw.clicked.connect(self._on_set_password)
        row_pw.addWidget(self.btn_set_pw)
        sec_layout.addLayout(row_pw)

        # 自动锁屏时长
        row_lock = QHBoxLayout()
        row_lock.setSpacing(8)
        lbl_lock = QLabel("无操作自动锁屏:")
        lbl_lock.setStyleSheet("color: #37474F;")
        row_lock.addWidget(lbl_lock)
        self.cmb_lock = QComboBox()
        self.cmb_lock.addItem("不自动锁", 0)
        self.cmb_lock.addItem("1 分钟", 1)
        self.cmb_lock.addItem("3 分钟", 3)
        self.cmb_lock.addItem("5 分钟", 5)
        self.cmb_lock.addItem("10 分钟", 10)
        self.cmb_lock.addItem("30 分钟", 30)
        row_lock.addWidget(self.cmb_lock, 1)
        sec_layout.addLayout(row_lock)

        sec_tip = QLabel(
            "💡 自动锁屏只在你启用了密码后生效,锁屏后输密码可解锁"
        )
        sec_tip.setStyleSheet("color: #78909C; font-size: 11px;")
        sec_tip.setWordWrap(True)
        sec_layout.addWidget(sec_tip)

        root.addWidget(sec_box)

        # ===== V2.18 提示分组 =====
        notify_box = QGroupBox("🔔 任务完成提示")
        notify_box.setObjectName("NotifyBox")
        notify_layout = QVBoxLayout(notify_box)
        notify_layout.setSpacing(6)

        notify_hint = QLabel(
            "完成任务时,可选是否播提示音 + 标题栏闪一下。\n"
            "💡 关闭声音后仍会显示标题栏闪"
        )
        notify_hint.setStyleSheet("color: #607D8B; font-size: 11px;")
        notify_hint.setWordWrap(True)
        notify_layout.addWidget(notify_hint)

        # 声音 checkbox
        sound_row = QHBoxLayout()
        self.chk_sound = QCheckBox("🔊 播放提示音(Windows)")
        self.chk_sound.setChecked(bool(load_notify_pref("sound", NOTIFY_SOUND_DEFAULT)))
        sound_row.addWidget(self.chk_sound)
        sound_row.addStretch(1)
        # 频率
        sound_row.addWidget(QLabel("频率:"))
        self.spin_freq = QSpinBox()
        self.spin_freq.setRange(100, 5000)
        self.spin_freq.setSingleStep(50)
        self.spin_freq.setValue(int(load_notify_pref("sound_freq", NOTIFY_SOUND_FREQ_DEFAULT) or 1200))
        self.spin_freq.setSuffix(" Hz")
        sound_row.addWidget(self.spin_freq)
        # 试听按钮
        btn_test_sound = QPushButton("▶ 试听")
        btn_test_sound.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_test_sound.clicked.connect(self._on_test_sound)
        sound_row.addWidget(btn_test_sound)
        notify_layout.addLayout(sound_row)

        # 标题闪
        self.chk_flash = QCheckBox("⚡ 标题栏闪一下(200ms)")
        self.chk_flash.setChecked(bool(load_notify_pref("flash", NOTIFY_FLASH_DEFAULT)))
        notify_layout.addWidget(self.chk_flash)

        root.addWidget(notify_box)

        # ===== V2.12 桌面浮窗分组 =====
        floating_box = QGroupBox("🎈 桌面浮窗")
        floating_box.setObjectName("FloatingBox")
        floating_layout = QVBoxLayout(floating_box)
        floating_layout.setSpacing(8)

        float_hint = QLabel(
            "调整桌面浮窗的位置记忆和透明度。\n"
            "💡 直接拖动浮窗到你想要的位置,程序会自动记住。"
        )
        float_hint.setStyleSheet("color: #607D8B; font-size: 11px;")
        float_hint.setWordWrap(True)
        floating_layout.addWidget(float_hint)

        # 透明度滑块
        opacity_row = QHBoxLayout()
        opacity_row.addWidget(QLabel("透明度:"))
        self.slider_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacity.setRange(50, 100)
        self.slider_opacity.setSingleStep(5)
        self.slider_opacity.setPageStep(10)
        self.slider_opacity.setValue(load_floating_opacity())
        opacity_row.addWidget(self.slider_opacity, 1)
        self.lbl_opacity = QLabel(f"{self.slider_opacity.value()}%")
        self.lbl_opacity.setMinimumWidth(40)
        self.lbl_opacity.setStyleSheet("font-weight: 700; color: #1565C0;")
        opacity_row.addWidget(self.lbl_opacity)
        self.slider_opacity.valueChanged.connect(self._on_opacity_changed)
        floating_layout.addLayout(opacity_row)

        # 重置位置按钮
        reset_row = QHBoxLayout()
        btn_reset_float = QPushButton("🔄 浮窗位置还原到右下角")
        btn_reset_float.setObjectName("ResetFloatBtn")
        btn_reset_float.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset_float.clicked.connect(self._on_reset_floating)
        reset_row.addWidget(btn_reset_float)
        reset_row.addStretch(1)
        floating_layout.addLayout(reset_row)

        root.addWidget(floating_box)

        # ===== V2.11 快捷键分组 =====
        shortcut_box = QGroupBox("⌨️ 快捷键")
        shortcut_box.setObjectName("ShortcutBox")
        shortcut_layout = QVBoxLayout(shortcut_box)
        shortcut_layout.setSpacing(6)

        sc_hint = QLabel(
            "点击输入框,按下你想用的键组合即可。\n"
            "同一键只能分配给一个动作,冲突时会提示。"
        )
        sc_hint.setStyleSheet("color: #607D8B; font-size: 11px;")
        sc_hint.setWordWrap(True)
        shortcut_layout.addWidget(sc_hint)

        sc_top_row = QHBoxLayout()
        btn_reset_sc = QPushButton("🔄 全部恢复默认")
        btn_reset_sc.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset_sc.clicked.connect(self._on_reset_shortcuts)
        sc_top_row.addWidget(btn_reset_sc)
        sc_top_row.addStretch(1)
        shortcut_layout.addLayout(sc_top_row)

        self._sc_edits = {}  # action_id -> QKeySequenceEdit
        for action_id, default_key, category, label, desc in SHORTCUTS_CONFIG:
            row = QHBoxLayout()
            lbl = QLabel(f"{label}:")
            lbl.setMinimumWidth(90)
            row.addWidget(lbl)
            edit = QKeySequenceEdit(QKeySequence(default_key))
            edit.setMinimumWidth(160)
            row.addWidget(edit)
            hint_lbl = QLabel(f"默认 {default_key}")
            hint_lbl.setStyleSheet("color: #90A4AE; font-size: 10px;")
            row.addWidget(hint_lbl)
            row.addStretch(1)
            shortcut_layout.addLayout(row)
            self._sc_edits[action_id] = edit

        root.addWidget(shortcut_box)

        # ===== WebDAV 分组 =====
        webdav_box = QGroupBox("🔄 WebDAV 云同步（可选）")
        webdav_box.setObjectName("WebDAVBox")
        webdav_layout = QVBoxLayout(webdav_box)
        webdav_layout.setSpacing(8)

        # 提示
        hint = QLabel(
            "支持坚果云、Nextcloud、自建 WebDAV。\n"
            "百度网盘不支持标准 WebDAV，请用导出/导入。"
        )
        hint.setStyleSheet(
            "color: #607D8B; font-size: 11px; padding: 4px 0;"
        )
        hint.setWordWrap(True)
        webdav_layout.addWidget(hint)

        # 预设
        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("预设:"))
        self.cmb_preset = QComboBox()
        for url, name in PRESETS:
            self.cmb_preset.addItem(name, url)
        self.cmb_preset.currentIndexChanged.connect(self._on_preset_changed)
        preset_row.addWidget(self.cmb_preset, 1)
        webdav_layout.addLayout(preset_row)

        # URL
        url_row = QHBoxLayout()
        url_row.addWidget(QLabel("URL:"))
        self.edt_url = QLineEdit()
        self.edt_url.setPlaceholderText("https://dav.jianguoyun.com/dav/DayPlan/")
        self.edt_url.setMinimumWidth(320)
        url_row.addWidget(self.edt_url, 1)
        webdav_layout.addLayout(url_row)

        # 用户名
        user_row = QHBoxLayout()
        user_row.addWidget(QLabel("账号:"))
        self.edt_user = QLineEdit()
        self.edt_user.setPlaceholderText("WebDAV 用户名")
        user_row.addWidget(self.edt_user, 1)
        webdav_layout.addLayout(user_row)

        # 密码
        pwd_row = QHBoxLayout()
        pwd_row.addWidget(QLabel("密码:"))
        self.edt_pwd = QLineEdit()
        self.edt_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.edt_pwd.setPlaceholderText("WebDAV 密码（应用专用密码，不是登录密码）")
        pwd_row.addWidget(self.edt_pwd, 1)
        webdav_layout.addLayout(pwd_row)

        # 测试连接
        test_row = QHBoxLayout()
        self.btn_test = QPushButton("🔌 测试连接")
        self.btn_test.setObjectName("TestBtn")
        self.btn_test.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_test.clicked.connect(self._on_test)
        test_row.addWidget(self.btn_test)
        test_row.addStretch(1)
        self.lbl_test_result = QLabel("")
        self.lbl_test_result.setStyleSheet("font-size: 11px;")
        test_row.addWidget(self.lbl_test_result)
        webdav_layout.addLayout(test_row)

        root.addWidget(webdav_box)

        # ===== 数据目录分组 =====
        data_box = QGroupBox("📂 数据位置")
        data_box.setObjectName("DataBox")
        data_layout = QVBoxLayout(data_box)
        from ..storage import data_dir
        from pathlib import Path
        d = data_dir()
        lbl_dir = QLabel(f"任务数据：{d / 'tasks.json'}")
        lbl_dir.setStyleSheet("font-size: 11px; color: #455A64;")
        lbl_dir.setWordWrap(True)
        data_layout.addWidget(lbl_dir)
        lbl_backup = QLabel(f"自动备份：{d / 'backups'}")
        lbl_backup.setStyleSheet("font-size: 11px; color: #455A64;")
        lbl_backup.setWordWrap(True)
        data_layout.addWidget(lbl_backup)
        root.addWidget(data_box)

        root.addStretch(1)

        # ===== 底部按钮 =====
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFixedHeight(1)
        root.addWidget(sep)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        btn_cancel = QPushButton("取消")
        btn_cancel.setObjectName("CancelBtn")
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setFixedHeight(S(36))
        btn_cancel.setMinimumWidth(S(88))
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        btn_save = QPushButton("💾 保存")
        btn_save.setObjectName("PrimaryBtn")
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setFixedHeight(S(36))
        btn_save.setMinimumWidth(S(88))
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_save)
        # V2.7 baseline: 底部按钮放在 scroll 外,永远固定显示
        outer.addLayout(btn_row)

    def _load(self):
        from .. import security
        s = self._settings
        # V2.8 主题
        current_mode = self._user_prefs.get("theme_mode", "light")
        idx = self.cmb_theme.findData(current_mode)
        if idx >= 0:
            self.cmb_theme.setCurrentIndex(idx)
        # V3.1 密码状态
        self._refresh_pw_status()
        # V3.1 自动锁屏
        lock_min = security.get_auto_lock_minutes()
        idx = self.cmb_lock.findData(lock_min)
        if idx >= 0:
            self.cmb_lock.setCurrentIndex(idx)
        else:
            self.cmb_lock.setCurrentIndex(self.cmb_lock.findData(5))  # 默认 5 分钟
        # 旧 WebDAV
        self.edt_url.setText(s.get("webdav_url", ""))
        self.edt_user.setText(s.get("webdav_user", ""))
        self.edt_pwd.setText(s.get("webdav_pwd", ""))
        # 匹配预设
        url = s.get("webdav_url", "")
        for i, (u, _) in enumerate(PRESETS):
            if u and u == url:
                self.cmb_preset.setCurrentIndex(i)
                return
        # V2.11 快捷键
        sc_config = load_shortcuts()
        for action_id, edit in self._sc_edits.items():
            key = sc_config.get(action_id, "")
            edit.setKeySequence(QKeySequence(key))

    def _on_preset_changed(self, idx: int):
        url = self.cmb_preset.itemData(idx)
        if url:
            self.edt_url.setText(url)

    def _on_test(self):
        url = self.edt_url.text().strip()
        user = self.edt_user.text().strip()
        pwd = self.edt_pwd.text()
        if not url:
            self.lbl_test_result.setText("❌ 请先填 URL")
            self.lbl_test_result.setStyleSheet("color: #C62828; font-size: 11px;")
            return
        self.btn_test.setEnabled(False)
        self.lbl_test_result.setText("测试中…")
        self.lbl_test_result.setStyleSheet("color: #1976D2; font-size: 11px;")
        # 处理事件循环
        from PySide6.QtWidgets import QApplication
        QApplication.processEvents()
        try:
            client = WebDAVClient(url, user, pwd, timeout=10)
            ok, msg = client.test_connection()
            if ok:
                self.lbl_test_result.setText(f"✅ {msg}")
                self.lbl_test_result.setStyleSheet("color: #2E7D32; font-size: 11px;")
            else:
                self.lbl_test_result.setText(f"❌ {msg}")
                self.lbl_test_result.setStyleSheet("color: #C62828; font-size: 11px;")
        except Exception as e:
            self.lbl_test_result.setText(f"❌ {e}")
            self.lbl_test_result.setStyleSheet("color: #C62828; font-size: 11px;")
        finally:
            self.btn_test.setEnabled(True)

    def _on_save(self):
        from .. import security
        s = self._settings
        # V3.1.1 关键修复:用 merge 模式,不要整体覆盖 settings.json
        # 否则 password_hash (由 _on_set_password 单独写入) 会被丢失
        from ..storage import load_settings, save_settings
        s_old = load_settings()  # 包含 password_hash + salt + auto_lock_minutes
        s_new = dict(s_old)  # 保留所有旧字段(密码/锁屏时长等)
        s_new["webdav_url"] = s.get("webdav_url", s_old.get("webdav_url", ""))
        s_new["webdav_user"] = s.get("webdav_user", s_old.get("webdav_user", ""))
        s_new["webdav_pwd"] = s.get("webdav_pwd", s_old.get("webdav_pwd", ""))
        save_settings(s_new)
        # 同步到 self._settings
        self._settings = s_new
        # V3.1 自动锁屏时长
        try:
            lock_min = int(self.cmb_lock.currentData() or 5)
            security.set_auto_lock_minutes(lock_min)
        except Exception:
            pass
        # V2.8 主题
        new_mode = self.cmb_theme.currentData() or "light"
        if new_mode != theme_mode():
            set_theme_mode(new_mode)
            self._user_prefs["theme_mode"] = new_mode
        # V2.12 浮窗透明度
        save_floating_opacity(self.slider_opacity.value())
        # V2.12 同步到 self._user_prefs 防止后面 save_user_prefs 覆盖
        self._user_prefs["floating_opacity"] = self.slider_opacity.value()
        # V2.18 提示偏好
        save_notify_pref("sound", self.chk_sound.isChecked())
        save_notify_pref("flash", self.chk_flash.isChecked())
        save_notify_pref("sound_freq", int(self.spin_freq.value()))
        # V2.11 快捷键
        sc_dict = {aid: edit.keySequence().toString()
                   for aid, edit in self._sc_edits.items()}
        sc_dict = {k: v for k, v in sc_dict.items() if v}
        conflicts = check_shortcut_conflicts(sc_dict)
        if conflicts:
            lines = [f"• {get_action_label(a1)} 和 {get_action_label(a2)} 都用 [{key}]"
                     for a1, a2, key in conflicts]
            QMessageBox.warning(
                self, "⚠️ 快捷键冲突",
                "以下动作使用了相同的快捷键,未保存:\n\n" + "\n".join(lines) +
                "\n\n请改成不同的组合再保存。"
            )
            return
        save_shortcuts(sc_dict)
        # V2.11 同步到 self._user_prefs 防止后面 save_user_prefs 覆盖
        self._user_prefs["shortcuts"] = sc_dict
        # 通知主窗口重新创建 QShortcut
        parent = self.parent()
        if parent is not None and hasattr(parent, "reinstall_shortcuts"):
            try:
                parent.reinstall_shortcuts()
            except Exception:
                pass
        save_user_prefs(self._user_prefs)
        self.accept()

    def _on_reset_shortcuts(self):
        """V2.11 把所有快捷键输入框还原成默认值"""
        for action_id, edit in self._sc_edits.items():
            edit.setKeySequence(QKeySequence(get_default_key(action_id)))

    def _on_test_sound(self):
        """V2.18 试听当前频率"""
        try:
            import sys
            freq = int(self.spin_freq.value())
            if sys.platform == "win32":
                import winsound
                winsound.MessageBeep(freq)
            else:
                from PySide6.QtWidgets import QApplication
                QApplication.beep()
        except Exception as e:
            QMessageBox.warning(self, "试听失败", f"无法播放: {e}")

    def _on_opacity_changed(self, value: int):
        """V2.12 透明度滑块拖动 → 实时预览"""
        self.lbl_opacity.setText(f"{value}%")
        # 实时设到主窗口的浮窗上
        parent = self.parent()
        if parent is not None and hasattr(parent, "floating_widget"):
            try:
                parent.floating_widget.set_opacity(value)
            except Exception:
                pass

    def _on_reset_floating(self):
        """V2.12 还原浮窗位置到屏幕右下角 + 透明度 100%"""
        reset_floating()
        parent = self.parent()
        if parent is not None and hasattr(parent, "floating_widget"):
            try:
                fw = parent.floating_widget
                fw._position_at_corner()
                fw.set_opacity(100)
            except Exception:
                pass
        # 滑块和 label 同步
        self.slider_opacity.setValue(100)
        self.lbl_opacity.setText("100%")
        QMessageBox.information(self, "🎈 浮窗已还原", "浮窗位置已回到屏幕右下角,透明度恢复 100%。")

    # ============ V3.1 隐私安全 ============
    def _refresh_pw_status(self):
        """刷新密码状态显示"""
        from .. import security
        if security.is_password_enabled():
            self.lbl_pw_status.setText("🔐 密码保护:已启用")
            self.lbl_pw_status.setStyleSheet("color: #2E7D32; font-weight: 700;")
            self.btn_set_pw.setText("修改 / 关闭")
            self.btn_set_pw.setStyleSheet(
                "QPushButton { background: #FFEBEE; color: #C62828; "
                "border: 1px solid #E57373; border-radius: 4px; "
                "padding: 6px 14px; font-size: 12px; font-weight: 700; }"
                "QPushButton:hover { background: #FFCDD2; }"
            )
        else:
            self.lbl_pw_status.setText("🔓 密码保护:未启用")
            self.lbl_pw_status.setStyleSheet("color: #757575; font-weight: 700;")
            self.btn_set_pw.setText("设置密码")
            self.btn_set_pw.setStyleSheet(
                "QPushButton { background: #1976D2; color: white; "
                "border: 1px solid #1976D2; border-radius: 4px; "
                "padding: 6px 14px; font-size: 12px; font-weight: 700; }"
                "QPushButton:hover { background: #1565C0; }"
            )

    def _on_set_password(self):
        """设置/修改/关闭密码"""
        from .. import security
        from .password_dialog import PasswordDialog
        if security.is_password_enabled():
            # 修改模式:需要先输旧密码
            dlg = PasswordDialog(mode="change", parent=self)
            if dlg.exec() == PasswordDialog.DialogCode.Accepted and dlg.new_password:
                security.set_password(dlg.new_password)
                self._after_password_changed("✅ 密码已更新")
            else:
                pass
        else:
            # 设置模式
            dlg = PasswordDialog(mode="set", parent=self)
            if dlg.exec() == PasswordDialog.DialogCode.Accepted and dlg.new_password:
                security.set_password(dlg.new_password)
                self._after_password_changed("🔒 密码已设置")
        self._refresh_pw_status()

    def _after_password_changed(self, title: str):
        """V3.1.1 设完密码后的统一引导:提示立即重启(因为启动密码验证需要重启)"""
        from PySide6.QtWidgets import QMessageBox, QApplication
        import subprocess, sys, os
        ret = QMessageBox.question(
            self,
            title,
            "密码已保存到 settings.json。\n\n"
            "⚠️ 启动密码验证只在 DayPlan 启动时检查一次,\n"
            "所以你需要重启 DayPlan 才能启用。\n\n"
            "现在立即重启吗?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,  # 默认 Yes
        )
        if ret == QMessageBox.StandardButton.Yes:
            # 启动新进程(用同样的 Python 解释器 + main.py)
            try:
                # PyInstaller 打包后 sys.executable = DayPlan.exe
                # 开发模式 = python.exe main.py
                if getattr(sys, "frozen", False):
                    # 打包模式:直接启动 DayPlan.exe
                    subprocess.Popen([sys.executable])
                else:
                    # 开发模式:python main.py
                    main_py = os.path.join(os.path.dirname(__file__), "..", "..", "main.py")
                    subprocess.Popen([sys.executable, os.path.abspath(main_py)],
                                     cwd=os.path.dirname(os.path.abspath(main_py)))
            except Exception as e:
                QMessageBox.warning(self, "重启失败", f"自动重启失败,请手动重启 DayPlan。\n\n错误: {e}")
                return
            # 退出当前进程
            QApplication.instance().quit()
