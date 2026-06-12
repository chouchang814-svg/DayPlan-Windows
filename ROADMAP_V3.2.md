# DayPlan V3.2 路线图(2 周,5 大功能)

> 用户: 少爷
> 启动日期: 2026-06-08
> 状态: 规划中(明天起逐步实施)
> 目标版本: V3.2.0 → V3.2.5(每完成 1 功能升 1 个小版本)

## 项目现状(V3.1.3)
- ✅ 单实例(QSharedMemory) + 启动密码 + EULA
- ✅ 7 视图(7 视图切换流畅,V3.1.3 已优化 580ms→28ms)
- ✅ 9 饼图统计 + 7 天趋势 + 类别/优先级/标签柱图
- ✅ 番茄钟 + 提醒 + 托盘 + WebDAV
- ✅ 暗/亮主题
- ✅ 多选 + section header(业主 chip)
- 已有:`templates.py`(V2.4 预置 10 套,只读,无用户自建)
- 已有:`pomodoro.py`(198 行,基础番茄钟)
- 已有:`tray.py`(101 行,系统托盘)
- 已有:`backup.py`(基础备份)

## 5 大功能优先级

### 🥇 F1: 全局快捷键添加任务(V3.2.1,第 1-2 天)
**目标**:按 `Ctrl+Shift+A` 在**任何应用**下弹小窗,输入 + 回车 → 直接入列
**核心文件**:
- 新建 `app/quick_add.py`(QuickAddDialog + 启动器)
- `app/main_window.py`:`__init__` 末尾启动全局快捷键
- `app/tray.py`:菜单加"快速添加"项
**技术选型**:
- `keyboard` 库(需要 pip install keyboard,管理员权限)
- 或 `pynput.keyboard.Listener`(跨平台更好)
- 或纯 Qt `QShortcut`(只在 DayPlan 窗口激活时有效——**不满足"任何应用"**)
**推荐**: `pynput`(无管理员权限,跨平台)
**实现要点**:
- 监听 Ctrl+Shift+A → 弹 QDialog(无边框,屏幕中央偏上)
- QDialog 内:QLineEdit + QComboBox(优先级/分类) + 回车触发
- 入列后自动关窗(可选保留) + 飞入动画(可选,锦上添花)
- 已激活 DayPlan 主窗口时:不抢焦点(检查前台窗口)
- 重复按 Ctrl+Shift+A:切换开/关
**测试**:
- [ ] 浏览器/记事本/VS Code 等任意应用下,Ctrl+Shift+A 弹窗
- [ ] 输入 + Enter 任务被保存
- [ ] DayPlan 主窗口更新
- [ ] 多次按下不卡死
- [ ] 重启 DayPlan 后快捷键仍有效

### 🥈 F2: 月度回顾报告(V3.2.2,第 3-4 天)
**目标**:月底点"导出月报" → HTML 单页报告(含图表截图)
**核心文件**:
- 新建 `app/report.py`(ReportGenerator 类)
- `app/main_window.py`:菜单"文件→导出月报"
- 输出:`reports/2026-06.html`(自包含 CSS/JS/图片 base64)
**实现要点**:
- 数据:本月完成/未完成数、日均完成数、按周/按日趋势
- 图表:复用 stats_view 的 7 天趋势 + 9 饼图,`widget.grab()` 转 base64 PNG
- 页面:大标题 + 月份 + KPI 4 卡 + 趋势图 + 饼图 + 任务清单
- 模板:Jinja2 或 f-string
- 导出:用 `QFileDialog.getSaveFileName` 选位置
**依赖**: `jinja2`(纯 Python,易打包)
**测试**:
- [ ] 导出 6 月报告,打开 HTML 美观
- [ ] 含当月所有完成任务的清单
- [ ] 图表清晰
- [ ] 离线打开(图片 base64 内嵌)

### 🥉 F3: 用户自定义任务模板(V3.2.3,第 5-6 天)
**目标**:把常用任务组合保存为"我的模板",下次点一下整套创建
**核心文件**:
- 扩展 `app/templates.py`:加 `UserTemplateStore`(保存到 `user_templates.json`)
- `app/views/all_view.py` 或新建 `app/views/templates_view.py`:`我的模板` 标签页
- `app/main_window.py`:导航栏加"模板"图标
**实现要点**:
- 模板数据结构:`{name, items: [{title, priority, category, repeat}], created_at}`
- 模板视图:左侧模板列表(可编辑/删除) + 右侧预览
- "保存为模板"按钮:在所有视图的批量选中状态下出现
- 模板生成:复用 `apply_template()` 加 datetime
**测试**:
- [ ] 创建"每日晨间流程"模板
- [ ] 一键生成 5 个任务到今天
- [ ] 编辑/删除模板
- [ ] 模板可导出/导入(JSON)

### 🏅 F4: 任务关联番茄钟(V3.2.4,第 7-9 天)
**目标**:启动番茄时绑定到任务,完成时自动累加 `focused_minutes`
**核心文件**:
- `app/models.py`:Task 加 `focused_minutes: int = 0` 字段
- `app/storage.py`:tasks.json 兼容加载(默认值)
- `app/pomodoro.py`:加 `bind_task(task_id)` 方法 + 完成时累加
- `app/main_window.py`:番茄钟面板加"绑定任务"下拉
- `app/widgets/task_card.py`:显示"🎯 1.5h"(如有 focused_minutes)
- `app/views/stats_view.py`:加"周专注时长"柱图
**实现要点**:
- 番茄启动前可选绑任务(默认 None)
- 完成时:`task.focused_minutes += 25`(或自定义时长)
- 同一任务多次番茄累加
- 周专注:聚合本周 focused_minutes 增量
**测试**:
- [ ] 启动番茄时绑任务,完成后任务卡片显示时长
- [ ] 多个任务分别累加正确
- [ ] 统计页周专注柱图显示

### 🎖️ F5: 成就/勋章系统(V3.2.5,第 10-12 天)
**目标**:连续打卡/完成数自动解锁勋章,主页顶显示勋章墙
**核心文件**:
- 新建 `app/achievements.py`:勋章定义 + 解锁规则
- 新建 `app/views/achievements_view.py`:勋章墙视图
- `app/main_window.py`:主页顶加水平勋章栏(显示前 5 个)
- `app/views/stats_view.py`:"成就"小卡片(显示已解锁/总数)
**勋章定义**:
- 🟢 初出茅庐:完成 1 个任务
- 🔥 三日连击:连续 3 天有完成
- 🌟 周冠军:连续 7 天
- 🏆 月度大师:连续 30 天
- 💯 百战百胜:累计完成 100 任务
- 🚀 千锤百炼:累计 1000 任务
- 🍅 番茄新手:累计 10 个番茄
- 🍅 番茄达人:累计 100 个番茄
- ⏰ 早起鸟:早上 6-8 点完成任务
- 🌙 夜猫子:晚上 10-12 点完成任务
**数据存储**:`achievements.json` 保存 `{unlocked: [{key, unlocked_at}]}`
**测试**:
- [ ] 完成 1 任务,初出茅庐解锁
- [ ] 连续 3 天完成,三日连击解锁
- [ ] 勋章墙显示解锁时间
- [ ] 重启不丢失

## 通用任务(贯穿全程)

### 测试 + 打包(每天最后 1 小时)
- 每个功能完成 → 写 1 个 test_xxx.py 验证
- 全部 5 功能完成 → 升 V3.2.5 → 打包 Setup.exe

### 业主验收清单(每版)
- [ ] 启动流畅(无白屏/卡顿)
- [ ] 切换视图仍 <50ms(F1/F4 要注意)
- [ ] 数据兼容 V3.1.3(老用户升级不丢数据)
- [ ] 安装包 < 50MB
- [ ] 卸载干净(无残留)

## 关键文件改动一览

```
dayplan/
├── main.py                       # 无需改
├── app/
│   ├── __init__.py              # APP_VERSION 0.0.1 → 3.2.x
│   ├── main_window.py           # 集成 5 功能
│   ├── models.py                # Task 加 focused_minutes
│   ├── storage.py               # 兼容老数据
│   ├── templates.py             # 扩展:加用户模板
│   ├── pomodoro.py              # 扩展:bind_task
│   ├── tray.py                  # 加"快速添加"菜单
│   ├── widgets/
│   │   └── task_card.py         # 显示 focused_minutes
│   ├── views/
│   │   ├── base_view.py         # 5 功能可能复用
│   │   ├── stats_view.py        # 加"周专注"柱图
│   │   ├── achievements_view.py # 新建
│   │   └── templates_view.py    # 新建(可选)
│   ├── quick_add.py             # F1 新建
│   ├── report.py                # F2 新建
│   └── achievements.py          # F5 新建
├── reports/                     # F2 输出目录
├── installer.iss                # 版本号 3.1.3 → 3.2.x
└── ROADMAP_V3.2.md             # 本文件
```

## 风险 + 缓解

| 风险 | 缓解 |
|---|---|
| F1 `pynput` 在某些 Windows 配置被拦截 | 备选 `keyboard` + UAC 提示 |
| F2 图表 base64 大,HTML 打开慢 | 单页 200KB 内可接受;大图压缩 |
| F3 模板被滥用,任务堆积 | 模板生成时弹确认框 |
| F4 focused_minutes 累加错误 | 单元测试覆盖边界(暂停/重置) |
| F5 勋章规则被吐槽不合理 | 先内置 5 个,留配置接口让用户自定义 |

## 明天开工启动步骤

1. `cd C:\Users\Administrator\AI-Workspace\projects\dayplan`
2. `pip install pynput jinja2`(F1 + F2 依赖)
3. 创建 `app/quick_add.py`(F1 起手)
4. 先做 F1 → 测试 → 打包 V3.2.1
5. 再做 F2/F3/F4/F5

## 升级协议
- 业主按编号清单反馈(已确认)
- 5+ 问题一次性全改完再报告(已确认)
- "重新做 / 改名 / 你不能照抄" = 产品级重构(已确认)
- 过去的想法默认不加,除非明确说"加"(V3.2 5 功能已确认)
