<div align="center">

# 📅 DayPlan

**你的工作计划小助手**

一款专为 Windows 桌面打造的个人日程管理应用 · 简洁、强大、完全离线

[![Version](https://img.shields.io/badge/version-3.3.1-blue.svg)](https://github.com/chouchang814-svg/DayPlan-Windows/releases)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)]()
[![Python](https://img.shields.io/badge/python-3.11+-green.svg)]()
[![License](https://img.shields.io/badge/license-MIT-orange.svg)](LICENSE)

[📥 下载安装包](https://github.com/chouchang814-svg/DayPlan-Windows/releases) · [📋 版本历史](#-版本历史) · [🐛 反馈问题](https://github.com/chouchang814-svg/DayPlan-Windows/issues)

</div>

---

## ✨ 这是什么？

**DayPlan** 是一款轻量级的 Windows 桌面日程管理工具。它帮你把"今天要做什么"、"这周要完成什么"、"每月目标是什么"这些计划变得清晰可见。**虽然计划赶不上变化，但是没有计划就没有目标，做个懂规划的人，事事必定胸有成竹。**

---

## 🎯 核心功能

### 📝 任务管理
- ✅ 增删改查任务，支持**优先级**（高/中/低）和**标签**分类
- 🔁 **重复任务**：每天/每周/每月/自定义周期自动生成
- 📋 **任务模板**：把常用计划保存成模板，一键套用
- 🏷️ 批量改优先级 / 批量加标签
- 🔍 全局搜索（标题/标签/备注）

### 📆 多视图日历
| 视图 | 用途 |
|------|------|
| **月视图** | 看整月安排，标记有任务的日子 |
| **周视图** | 一周 7 天分布 |
| **日视图** | 今天的详细待办清单 |
| **已完成** | 历史归档 |
| **全部任务** | 一览所有未完成任务 |
| **统计** | 完成率、趋势图 |
| **模板** | 管理任务模板 |

### 🍅 番茄钟（Pomodoro）
- 内置番茄工作法计时器
- 可作为悬浮小窗，不打扰当前工作

### 🔔 智能提醒
- ⏰ 临近任务自动**弹窗 + 声音 + 托盘闪烁**
- 🔒 屏幕锁定覆盖层保护隐私

### 💾 数据安全
- 🔐 **密码保护**：进入应用需要口令
- 💿 **本地备份**：一键导出 / 还原
- 🌐 **可选云同步**：跨设备同步任务数据

### ⌨️ 快捷键 + 个性化
- 所有常用操作都有快捷键（可自定义）
- 浅色 / 深色主题切换
- 系统托盘常驻，关窗口不退出

---

## 📥 安装方法

### 方式一：直接下载安装包（推荐普通用户）

前往 [**Releases 页面**](https://github.com/chouchang814-svg/DayPlan-Windows/releases) 下载最新的 `DayPlan-3.3.1-Setup.exe`：

1. 双击 `DayPlan-3.3.1-Setup.exe`
2. 选择安装路径（默认 `C:\Program Files\DayPlan`）
3. 完成安装 → 桌面双击 **DayPlan** 图标启动

> 💡 安装包内置 Inno Setup 安装器，**无需额外安装 Python**。

### 方式二：从源码运行（开发者）

```bash
# 克隆仓库
git clone https://github.com/chouchang814-svg/DayPlan-Windows.git
cd DayPlan-Windows

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 运行
python main.py
```

---

## 🛠️ 技术栈

| 模块 | 用途 |
|------|------|
| **Python 3.11+** | 主语言 |
| **PySide6** | 桌面 UI 框架（Qt） |
| **SQLite** | 本地数据存储 |
| **PyInstaller** | 打包成单文件 exe |
| **Inno Setup** | 生成 Windows 安装器 |

---

## 📦 打包方法（开发者）

```bash
# 1. 打包成 exe
python build.py
# 产物在 dist/DayPlan/

# 2. 生成安装器（需要先安装 Inno Setup）
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
# 产物在 installer_output/DayPlan-3.3.1-Setup.exe
```

---

## 📋 版本历史

| 版本 | 日期 | 重点 |
|------|------|------|
| **3.3.1** | 2026-06 | 最新稳定版 |
| 3.2.4 | 2026-06 | 修复若干 bug |
| 3.2.3 | 2026-06 | UI 优化 |
| 3.2.2 | 2026-06 | 性能提升 |
| 3.2.1 | 2026-06 | 新增批量操作 |
| 3.1.3 | 2026-06 | 番茄钟 + 悬浮窗 |
| 3.1.2 | 2026-06 | 快捷键系统 |
| 3.1.0~3.1.1 | 2026-06 | 密码保护 + 锁定层 |
| 3.0.x | 2026-06 | 多视图日历、重复任务、模板 |

完整发布说明请看 [Releases 页面](https://github.com/chouchang814-svg/DayPlan-Windows/releases)。

---

## 📂 项目结构

```
DayPlan-Windows/
├── main.py                  # 程序入口
├── build.py                 # PyInstaller 打包脚本
├── DayPlan.spec             # PyInstaller 配置
├── installer.iss            # Inno Setup 安装器配置
├── requirements.txt         # Python 依赖
├── license.txt              # EULA 许可协议
└── app/                     # 核心代码
    ├── __init__.py          # APP_NAME / APP_VERSION
    ├── main_window.py       # 主窗口
    ├── models.py            # 任务数据模型
    ├── storage.py           # 数据持久化
    ├── tray.py              # 系统托盘
    ├── reminder.py          # 提醒系统
    ├── pomodoro.py          # 番茄钟
    ├── report.py            # 统计报告
    ├── security.py          # 密码/加密
    ├── sync.py              # 云同步
    ├── templates.py         # 任务模板
    ├── user_templates.py    # 用户模板
    ├── repeat_generator.py  # 重复任务生成
    ├── quick_add.py         # 快速添加面板
    ├── shortcuts_config.py  # 快捷键配置
    ├── styles.py            # 全局样式
    ├── responsive.py        # 响应式布局
    ├── backup.py            # 备份还原
    ├── views/               # 各视图（日/周/月/统计…）
    ├── widgets/             # 自定义控件
    └── resources/           # 图标/主题资源
```

---

## 🤝 反馈

发现 bug 或有功能建议？欢迎提 [Issue](https://github.com/chouchang814-svg/DayPlan-Windows/issues)。

---

## 📄 许可证

本项目使用 **MIT License** 开源，可自由使用、修改、分发。详见 `LICENSE` 文件。

---

<div align="center">

**⭐ 如果觉得有用，欢迎给个 Star！**

Made with ❤️ by [chouchang814-svg](https://github.com/chouchang814-svg)

</div>