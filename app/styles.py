"""QSS 样式 + 主题色配置 - V2.8 加入 mode(明亮/暗夜)切换"""

# ============ 主题模式常量 ============
MODE_LIGHT = "light"
MODE_DARK = "dark"

ALL_MODES = [MODE_LIGHT, MODE_DARK]


# ============ 5 视图主题(明亮模式)============
DAY_THEME = {
    "label": "📅 日计划",
    "primary": "#FF8A65", "primary_dark": "#D84315",
    "primary_light": "#FFCCBC", "primary_glow": "#FFAB91",
    "bg_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #FFF8F0, stop:0.5 #FFEFE0, stop:1 #FFE0B2)",
    "card_bg": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #FFF3E0)",
    "card_stripe": "#FF8A65",
    "text_main": "#3E2723", "text_sub": "#6D4C41",
}

WEEK_THEME = {
    "label": "🗓 周计划",
    "primary": "#42A5F5", "primary_dark": "#0277BD",
    "primary_light": "#BBDEFB", "primary_glow": "#90CAF9",
    "bg_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #F0F9FF, stop:0.5 #E1F5FE, stop:1 #B3E5FC)",
    "card_bg": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #F0FAFE)",
    "card_stripe": "#42A5F5",
    "text_main": "#0D3F5C", "text_sub": "#3F6890",
}

MONTH_THEME = {
    "label": "📆 月计划",
    "primary": "#9575CD", "primary_dark": "#5E35B1",
    "primary_light": "#D1C4E9", "primary_glow": "#B39DDB",
    "bg_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #F8F4FC, stop:0.5 #EDE7F6, stop:1 #D1C4E9)",
    "card_bg": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #F5F0FB)",
    "card_stripe": "#9575CD",
    "text_main": "#311B92", "text_sub": "#5E4B8B",
}

DONE_THEME = {
    "label": "✅ 已完成",
    "primary": "#66BB6A", "primary_dark": "#2E7D32",
    "primary_light": "#C8E6C9", "primary_glow": "#A5D6A7",
    "bg_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #F4FBF4, stop:0.5 #E8F5E9, stop:1 #C8E6C9)",
    "card_bg": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #F1F8E9)",
    "card_stripe": "#66BB6A",
    "text_main": "#1B5E20", "text_sub": "#558B2F",
}

ALL_THEME = {
    "label": "🗂 全部计划",
    "primary": "#4DB6AC", "primary_dark": "#00695C",
    "primary_light": "#B2DFDB", "primary_glow": "#80CBC4",
    "bg_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #F0F9F8, stop:0.5 #E0F2F1, stop:1 #B2DFDB)",
    "card_bg": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #F0F9F8)",
    "card_stripe": "#4DB6AC",
    "text_main": "#004D40", "text_sub": "#00695C",
}

CALENDAR_THEME = {
    "label": "🗓 日历",
    "primary": "#F57C00", "primary_dark": "#E65100",
    "primary_light": "#FFE0B2", "primary_glow": "#FFB74D",
    "bg_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #FFF8F0, stop:0.5 #FFF3E0, stop:1 #FFE0B2)",
    "card_bg": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #FFF8E1)",
    "card_stripe": "#F57C00",
    "text_main": "#3E2723", "text_sub": "#6D4C41",
}


# ============ 5 视图主题(暗夜模式)============
# 复用 5 视图的 primary/p_dark 等强调色,bg 改深色,文字反色
def _darken(theme: dict) -> dict:
    """从明亮主题派生暗夜主题(bg 改深,文字改白)"""
    return {
        **theme,
        "bg_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1E1E2E, stop:0.5 #232336, stop:1 #1A1A28)",
        "card_bg": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2A2A3C, stop:1 #1F1F30)",
        "text_main": "#ECEFF4",  # 亮灰白
        "text_sub": "#B0BEC5",   # 中亮灰
    }

DAY_THEME_DARK = _darken(DAY_THEME)
WEEK_THEME_DARK = _darken(WEEK_THEME)
MONTH_THEME_DARK = _darken(MONTH_THEME)
DONE_THEME_DARK = _darken(DONE_THEME)
ALL_THEME_DARK = _darken(ALL_THEME)
CALENDAR_THEME_DARK = _darken(CALENDAR_THEME)


VIEWS = ["day", "week", "month", "calendar", "done", "all"]


def theme_for(view: str, mode: str = MODE_LIGHT) -> dict:
    """根据视图和模式返回主题"""
    light_map = {
        "day": DAY_THEME, "week": WEEK_THEME, "month": MONTH_THEME,
        "calendar": CALENDAR_THEME, "done": DONE_THEME, "all": ALL_THEME,
    }
    dark_map = {
        "day": DAY_THEME_DARK, "week": WEEK_THEME_DARK, "month": MONTH_THEME_DARK,
        "calendar": CALENDAR_THEME_DARK, "done": DONE_THEME_DARK, "all": ALL_THEME_DARK,
    }
    if mode == MODE_DARK:
        return dark_map.get(view, DAY_THEME_DARK)
    return light_map.get(view, DAY_THEME)


# ============ 状态色(模式无关,只用于色条/徽章)============
STATUS_STRIPE = {
    "pending":   "#FFB300",
    "imminent":  "#FFA726",
    "overdue":   "#EF5350",
    "completed": "#66BB6A",
    "early":     "#FFCA28",
}

URGENT_BG = "#FFEB3B"
URGENT_BG_DANGER = "#FF7043"
URGENT_TEXT = "#212121"


def main_qss(theme: dict, mode: str = MODE_LIGHT) -> str:
    """主窗口基础 QSS - V2.8 根据 mode 切换"""
    p = theme["primary"]
    pd = theme["primary_dark"]
    pl = theme["primary_light"]
    pg = theme["primary_glow"]

    # V2.8 暗色模式:导航/顶部栏/输入框反色
    if mode == MODE_DARK:
        # 暗色面板
        nav_bg = ("qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                  "stop:0 rgba(30, 30, 46, 250), stop:1 rgba(30, 30, 46, 220))")
        nav_border = "1px solid rgba(255, 255, 255, 15)"
        nav_text = "#ECEFF4"  # 主文字
        nav_text_idle = "#B0BEC5"  # 闲置文字
        nav_hover_bg = f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba({int(pl[1:3],16)},{int(pl[3:5],16)},{int(pl[5:7],16)},80), stop:0 rgba(30, 30, 46, 0))"
        topbar_bg = ("qlineargradient(x1:0, y1:0, x2:0, y2:1, "
                     "stop:0 rgba(30, 30, 46, 250), "
                     "stop:1 rgba(30, 30, 46, 200))")
        topbar_border_bottom = "1px solid rgba(255, 255, 255, 15)"
        topbar_border_top = "1px solid rgba(255, 255, 255, 8)"
        title_color = pg
        subtitle_color = "#90A4AE"
        dialog_bg = "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2A2A3C, stop:1 #1F1F30)"
        input_bg = "#1E1E2E"
        input_border = "1px solid rgba(255, 255, 255, 25)"
        input_focus_bg = "#2A2A3C"
        input_text_color = "#ECEFF4"
        label_color = "#ECEFF4"
        editor_title_color = pg
        # 卡片按钮
        card_btn_bg = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3C3C50, stop:1 #2A2A3C)"
        card_btn_text = "#ECEFF4"
        card_btn_hover = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4C4C60, stop:1 #3A3A4C)"
        # 日历按钮
        cal_btn_bg = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3C3C50, stop:1 #2A2A3C)"
        cal_btn_text = "#ECEFF4"
        cal_separator = "rgba(255, 255, 255, 25)"
        # selected 标签
        selected_bg = f"qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2A2A3C, stop:1 {pl})"
    else:
        # 明亮(原版)
        nav_bg = ("qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                  "stop:0 rgba(255, 255, 255, 245), stop:1 rgba(255, 255, 255, 220))")
        nav_border = "1px solid rgba(0, 0, 0, 20)"
        nav_text = "#ECEFF4"
        nav_text_idle = "#455A64"
        nav_hover_bg = f"qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {pl}, stop:1 rgba(255, 255, 255, 0))"
        topbar_bg = ("qlineargradient(x1:0, y1:0, x2:0, y2:1, "
                     "stop:0 rgba(255, 255, 255, 250), "
                     "stop:1 rgba(255, 255, 255, 200))")
        topbar_border_bottom = "1px solid rgba(0, 0, 0, 30)"
        topbar_border_top = "1px solid rgba(255, 255, 255, 220)"
        title_color = pd
        subtitle_color = "#607D8B"
        dialog_bg = "qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #FFFFFF, stop:1 #FAFAFA)"
        input_bg = "white"
        input_border = "2px solid #CFD8DC"
        input_focus_bg = "#FAFAFA"
        input_text_color = "#37474F"
        label_color = "#37474F"
        editor_title_color = pd
        card_btn_bg = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #F0F0F0)"
        card_btn_text = "#37474F"
        card_btn_hover = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #E0E0E0)"
        cal_btn_bg = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #F0F0F0)"
        cal_btn_text = pd
        cal_separator = pl
        selected_bg = f"qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 {pl})"

    return f"""
    QMainWindow {{
        background: {theme["bg_gradient"]};
    }}
    QWidget#central {{
        background: transparent;
    }}

    /* ===== 左侧导航 ===== */
    QFrame#NavSidebar {{
        background: {nav_bg};
        border-right: {nav_border};
    }}
    QLabel#BrandLabel {{
        color: {pd};
        font-size: 32px;
        font-weight: 900;
        padding: 22px 16px 4px 16px;
        background: transparent;
        letter-spacing: 2px;
    }}
    QLabel#BrandSubLabel {{
        color: #78909C;
        font-size: 11px;
        font-weight: 600;
        padding: 0 16px 18px 16px;
        background: transparent;
        letter-spacing: 1px;
    }}
    QPushButton#NavBtn {{
        background: transparent;
        color: {nav_text_idle};
        border: none;
        text-align: left;
        padding: 13px 18px;
        font-size: 15px;  /* 改回 V3.0 原始大小 */
        font-weight: 600;
        border-radius: 12px;
        margin: 3px 10px;
    }}
    QPushButton#NavBtn:hover {{
        background: {nav_hover_bg};
        color: {pd};
    }}
    QPushButton#NavBtn:checked {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {p}, stop:1 {pd});
        color: white;
        font-weight: 800;
        border: 1px solid {pd};
        padding: 13px 17px;
    }}
    QPushButton#NavBtn:checked:hover {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {pg}, stop:1 {p});
    }}

    /* V3.2.5 暗色模式适配:模板库/桌面浮窗/备份导出/云同步/设置 */
    QPushButton#ActionBtn {{
        background: {cal_btn_bg};
        color: {cal_btn_text};
        border: 1px solid rgba(0, 0, 0, 15);
        border-radius: 10px;
        font-size: 12px;
        font-weight: 700;
        padding: 4px 8px;
    }}
    QPushButton#ActionBtn:hover {{
        background: {pl};
        color: white;
        border: 1px solid {p};
    }}
    QPushButton#ActionBtn:pressed {{
        background: {pd};
        color: white;
    }}

    /* ===== 顶部工具条 ===== */
    QFrame#TopBar {{
        background: {topbar_bg};
        border-bottom: {topbar_border_bottom};
        border-top: {topbar_border_top};
    }}
    QLabel#ViewTitle {{
        color: {title_color};
        font-size: 26px;
        font-weight: 900;
        background: transparent;
        letter-spacing: 1px;
    }}
    QLabel#ViewSubTitle {{
        color: {subtitle_color};
        font-size: 13px;
        font-weight: 500;
        background: transparent;
    }}

    /* ===== 主操作按钮 ===== */
    QPushButton#PrimaryBtn {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {pg}, stop:0.5 {p}, stop:1 {pd});
        color: white;
        border: 1px solid {pd};
        padding: 9px 22px;
        border-radius: 20px;
        font-size: 14px;
        font-weight: 700;
        letter-spacing: 1px;
    }}
    QPushButton#PrimaryBtn:hover {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {p}, stop:1 {pd});
    }}
    QPushButton#PrimaryBtn:pressed {{
        background: {pd};
        padding: 10px 22px 8px 22px;
    }}

    /* ===== 打印按钮 ===== */
    QPushButton#PrintBtn {{
        background: {cal_btn_bg};
        color: {cal_btn_text};
        border: 1.5px solid {p};
        padding: 7px 18px;
        border-radius: 20px;
        font-size: 14px;
        font-weight: 700;
        letter-spacing: 1px;
    }}
    QPushButton#PrintBtn:hover {{
        background: {pl};
        color: white;
    }}
    QPushButton#PrintBtn:pressed {{
        background: {pd};
        color: white;
        padding: 8px 18px 6px 18px;
    }}

    /* ===== 滚动区 ===== */
    QScrollArea#TaskScroll {{
        background: transparent;
        border: none;
    }}
    QWidget#TaskScrollContent {{
        background: transparent;
    }}

    /* ===== 编辑器对话框 ===== */
    QDialog#TaskEditor {{
        background: {dialog_bg};
    }}
    QLabel#EditorTitle {{
        color: {editor_title_color};
        font-size: 22px;
        font-weight: 800;
        letter-spacing: 1px;
    }}
    QLineEdit, QTextEdit, QComboBox, QDateTimeEdit, QSpinBox {{
        border: {input_border};
        border-radius: 10px;
        padding: 8px 12px;
        background: {input_bg};
        color: {input_text_color};
        font-size: 14px;
        selection-background-color: {pl};
    }}
    QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDateTimeEdit:focus, QSpinBox:focus {{
        border: 2px solid {p};
        background: {input_focus_bg};
    }}
    QLabel {{
        color: {label_color};
        font-size: 13px;
    }}

    /* ===== V2.0 日历视图样式 ===== */
    QWidget#CalendarView {{
        background: transparent;
    }}
    QLabel#CalTitle {{
        color: {title_color};
        font-size: 18px;
        font-weight: 800;
        background: transparent;
    }}
    QLabel#CalSelectedLabel {{
        color: {editor_title_color};
        font-size: 13px;
        font-weight: 700;
        background: {selected_bg};
        padding: 5px 12px;
        border-radius: 12px;
        border: 1px solid {p};
    }}
    QPushButton#CalNavBtn {{
        background: {cal_btn_bg};
        color: {cal_btn_text};
        border: 1.5px solid {p};
        border-radius: 8px;
        font-size: 14px;
        font-weight: 800;
    }}
    QPushButton#CalNavBtn:hover {{
        background: {pl};
    }}
    QPushButton#CalModeBtn {{
        background: {cal_btn_bg};
        color: {cal_btn_text};
        border: 1.5px solid #CFD8DC;
        border-radius: 14px;
        padding: 4px 14px;
        font-size: 13px;
        font-weight: 700;
    }}
    QPushButton#CalModeBtn:hover {{
        border: 1.5px solid {p};
    }}
    QPushButton#CalModeBtn:checked {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {p}, stop:1 {pd});
        color: white;
        border: 1.5px solid {pd};
    }}
    QPushButton#CalTodayBtn {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {pg}, stop:1 {p});
        color: white;
        border: 1px solid {pd};
        border-radius: 14px;
        padding: 4px 14px;
        font-size: 13px;
        font-weight: 800;
    }}
    QPushButton#CalTodayBtn:hover {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {p}, stop:1 {pd});
    }}
    QFrame#CalSeparator {{
        background: {cal_separator};
        border: none;
        max-height: 2px;
    }}
    QLabel#CalListTitle {{
        color: {editor_title_color};
        font-size: 14px;
        font-weight: 800;
        padding: 4px 0;
    }}
    QScrollArea#CalTaskScroll {{
        background: transparent;
        border: none;
    }}
    """


# 任务卡片 QSS - V2.8 也跟 mode 切换
def card_qss(theme: dict, mode: str = MODE_LIGHT) -> str:
    p = theme["primary"]
    pd = theme["primary_dark"]
    pl = theme["primary_light"]
    urgent_bg = URGENT_BG
    bg = theme["card_bg"]
    text_main = theme["text_main"]
    text_sub = theme["text_sub"]

    if mode == MODE_DARK:
        # 暗色卡片按钮
        card_btn_bg = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3C3C50, stop:1 #2A2A3C)"
        card_btn_text = "#ECEFF4"
        card_btn_hover = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #4C4C60, stop:1 #3A3A4C)"
        card_btn_pressed = "#252535"
        card_btn_border = "1px solid rgba(255, 255, 255, 25)"
        card_border = "1px solid rgba(255, 255, 255, 30)"
        card_border_top = "1.5px solid rgba(255, 255, 255, 15)"
        cat_bg = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3C3C50, stop:1 #2A2A3C)"
    else:
        card_btn_bg = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #F0F0F0)"
        card_btn_text = "#37474F"
        card_btn_hover = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #FFFFFF, stop:1 #E0E0E0)"
        card_btn_pressed = "#D0D0D0"
        card_btn_border = "1px solid rgba(0, 0, 0, 30)"
        card_border = "1px solid rgba(0, 0, 0, 25)"
        card_border_top = "1.5px solid rgba(255, 255, 255, 200)"
        cat_bg = "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(255, 255, 255, 240), stop:1 rgba(255, 255, 255, 200))"

    return f"""
QFrame#TaskCard {{
    background: {bg};
    border-radius: 16px;
    border: {card_border};
    border-top: {card_border_top};
    border-bottom: 1.5px solid rgba(0, 0, 0, 40);
}}
QFrame#TaskCard[overdue="true"] {{
    border: 2px solid #EF9A9A;
    border-top: 2px solid #FFCDD2;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #FFEBEE, stop:1 {bg});
}}
QFrame#TaskCard[imminent="true"] {{
    border: 2px solid #FFCC80;
    border-top: 2px solid #FFE0B2;
}}
QFrame#TaskCard[highlighted="true"] {{
    border: 3px solid #42A5F5;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #E3F2FD, stop:1 #BBDEFB);
}}
/* V3.0 多选模式选中态:加粗主题色边框 */
QFrame#TaskCard[selected="true"] {{
    border: 3px solid {pd};
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {pl}, stop:1 #FFFFFF);
}}
/* V3.0 多选 checkbox */
QCheckBox#CardMultiCheck {{
    background: transparent;
    spacing: 0px;
    margin-left: 8px;
    margin-right: 4px;
}}
QCheckBox#CardMultiCheck::indicator {{
    width: 22px;
    height: 22px;
    border: 2px solid {p};
    border-radius: 5px;
    background: white;
}}
QCheckBox#CardMultiCheck::indicator:hover {{
    border: 2px solid {pd};
    background: {pl};
}}
QCheckBox#CardMultiCheck::indicator:checked {{
    background: {pd};
    border: 2px solid {pd};
    image: none;
}}
/* V3.0 批量操作工具栏 */
QFrame#BatchToolbar {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {p}, stop:1 {pd});
    border-radius: 12px;
    padding: 4px;
}}
QLabel#BatchCountLabel {{
    color: white;
    font-size: 14px;
    font-weight: 800;
    padding: 0 12px;
    background: transparent;
}}
QPushButton#BatchBtn {{
    background: rgba(255, 255, 255, 200);
    color: {pd};
    border: none;
    border-radius: 14px;
    padding: 7px 14px;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#BatchBtn:hover {{
    background: white;
}}
QPushButton#BatchBtn:disabled {{
    background: rgba(255, 255, 255, 80);
    color: rgba(255, 255, 255, 200);
}}
QPushButton#BatchBtnDanger {{
    background: rgba(183, 28, 28, 200);
    color: white;
    border: none;
    border-radius: 14px;
    padding: 7px 14px;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#BatchBtnDanger:hover {{
    background: rgba(183, 28, 28, 255);
}}
QPushButton#BatchBtnCancel {{
    background: transparent;
    color: white;
    border: 2px solid rgba(255, 255, 255, 200);
    border-radius: 14px;
    padding: 6px 14px;
    font-size: 13px;
    font-weight: 700;
}}
QPushButton#BatchBtnCancel:hover {{
    background: rgba(255, 255, 255, 30);
}}
QLabel#CardNumber {{
    color: {p};
    font-size: 17px;
    font-weight: 900;
    background: transparent;
    letter-spacing: 1px;
}}
QLabel#CardTitle {{
    color: {text_main};
    font-size: 15px;
    font-weight: 800;
    background: transparent;
    letter-spacing: 0.5px;
}}
QLabel#CardTime {{
    color: {text_sub};
    font-size: 12px;
    font-weight: 500;
    background: transparent;
}}
QLabel#CardCategory {{
    color: {pd};
    background: {cat_bg};
    padding: 3px 9px;
    border-radius: 8px;
    font-size: 11px;
    font-weight: 700;
    border: 1px solid rgba(0, 0, 0, 15);
}}
QLabel#CardDesc {{
    color: {text_sub};
    font-size: 12px;
    background: transparent;
}}
QLabel#CardBadge {{
    color: white;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {p}, stop:1 {pd});
    padding: 4px 11px;
    border-radius: 11px;
    font-size: 11px;
    font-weight: 800;
    border: 1px solid {pd};
}}
/* V3.0.1 优先级圆点 - 配色直接在 widget 端 setStyleSheet 设(此段 QSS 已弃用) */
QFrame#CardPriorityBadge {{
    /* 兜底:16x16 圆角,无 border。颜色由 task_card.py 动态设 background-color */
    border: none;
    border-radius: 8px;
}}
QLabel#CardUrgentTag {{
    color: #212121;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 #FFEE58, stop:1 {urgent_bg});
    padding: 3px 8px;
    border-radius: 8px;
    font-size: 11px;
    font-weight: 800;
    border: 1px solid rgba(0, 0, 0, 30);
}}
QPushButton#CardAction {{
    background: {card_btn_bg};
    color: {card_btn_text};
    border: {card_btn_border};
    border-bottom: 1.5px solid rgba(0, 0, 0, 50);
    border-radius: 11px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 700;
}}
QPushButton#CardAction:hover {{
    background: {card_btn_hover};
}}
QPushButton#CardAction:pressed {{
    background: {card_btn_pressed};
    border-bottom: 1px solid rgba(0, 0, 0, 30);
    padding: 6px 12px 4px 12px;
}}

"""


# 兼容旧代码:CARD_BASE 保留,但用函数包装
def CARD_BASE(theme: dict, mode: str = MODE_LIGHT) -> str:
    """兼容旧 task_card.py 用的常量名(V2.7 之前)"""
    return card_qss(theme, mode)
