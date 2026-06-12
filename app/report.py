"""
V3.2.2 月度回顾报告 — 自包含 HTML 单页报告
================================================
- KPI 4 卡（完成数 / 总任务 / 完成率 / 日均）
- 每日完成趋势（inline CSS 柱状图）
- 优先级分布（inline SVG 圆环）
- 分类分布（inline CSS 横向柱图）
- 完成任务清单（表格）

设计目标:
  1. 纯 HTML + inline CSS/SVG,无外部依赖(不引 jinja2/无 base64 图片)
  2. 单文件 HTML,离线打开,双击即看
  3. 复用统计页数据源(同一个 tasks 列表)
"""
from __future__ import annotations
from datetime import date, datetime
from typing import List, Dict, Tuple
from collections import Counter

from .models import Task, PENDING, COMPLETED, EARLY, OVERDUE


# 状态常量映射(报告里展示用)
STATUS_LABELS = {
    PENDING: "未完成",
    COMPLETED: "已完成",
    EARLY: "提前完成",
    OVERDUE: "已过期",
}

# 优先级映射
PRIORITY_LABELS = {0: "无", 1: "低", 2: "中", 3: "高"}
PRIORITY_COLORS = {
    0: "#B0BEC5",  # 灰
    1: "#81D4FA",  # 浅蓝
    2: "#FFB74D",  # 橙
    3: "#E57373",  # 红
}

# 分类颜色(自动分配,fallback 灰)
_CATEGORY_PALETTE = [
    "#FF8A65", "#4DB6AC", "#7986CB", "#FFD54F", "#A1887F",
    "#90A4AE", "#BA68C8", "#4DD0E1", "#AED581", "#FFB74D",
]


def _parse_due_iso(s) -> Tuple[int, int]:
    """从 Task.due_at 拿 (year, month)。失败返回 (0, 0)。"""
    if not s:
        return (0, 0)
    try:
        dt = datetime.fromisoformat(s)
        return (dt.year, dt.month)
    except Exception:
        try:
            d = date.fromisoformat(s[:10])
            return (d.year, d.month)
        except Exception:
            return (0, 0)


class ReportGenerator:
    """V3.2.2 月度报告生成器"""

    def __init__(self, tasks: List[Task], year: int, month: int):
        self.year = year
        self.month = month
        # 本月任务(按 due_at 过滤)
        self.month_tasks = [t for t in tasks if _parse_due_iso(t.due_at) == (year, month)]

    # =================== 统计 ===================
    def _stats(self) -> dict:
        total = len(self.month_tasks)
        # 已完成 = COMPLETED + EARLY(提前完成也是完成)
        completed = sum(1 for t in self.month_tasks if t.get_status() in (COMPLETED, EARLY))
        early = sum(1 for t in self.month_tasks if t.get_status() == EARLY)
        overdue = sum(1 for t in self.month_tasks if t.get_status() == OVERDUE)
        rate = (completed / total * 100) if total else 0
        # 本月天数
        if self.month == 12:
            nxt = date(self.year + 1, 1, 1)
        else:
            nxt = date(self.year, self.month + 1, 1)
        days = (nxt - date(self.year, self.month, 1)).days
        avg = completed / days if days else 0
        return {
            "total": total,
            "completed": completed,
            "early": early,
            "overdue": overdue,
            "rate": rate,
            "avg": avg,
            "days": days,
        }

    def _daily_completion(self) -> List[int]:
        """本月 1..N 日的"完成/提前完成"任务数"""
        if self.month == 12:
            nxt = date(self.year + 1, 1, 1)
        else:
            nxt = date(self.year, self.month + 1, 1)
        days = (nxt - date(self.year, self.month, 1)).days
        counts = [0] * days
        for t in self.month_tasks:
            if t.get_status() not in (COMPLETED, EARLY):
                continue
            y, m = _parse_due_iso(t.due_at)
            if (y, m) == (self.year, self.month):
                d = datetime.fromisoformat(t.due_at).day
                if 1 <= d <= days:
                    counts[d - 1] += 1
        return counts

    def _priority_distribution(self) -> List[Tuple[int, int]]:
        """返回 [(priority, count), ...] 按优先级升序"""
        c = Counter()
        for t in self.month_tasks:
            c[t.priority] += 1
        return sorted(c.items())

    def _category_distribution(self) -> List[Tuple[str, int]]:
        """返回 [(category, completed_count), ...] 按数量降序"""
        c = Counter()
        for t in self.month_tasks:
            if t.get_status() in (COMPLETED, EARLY):
                cat = t.category or "默认"
                c[cat] += 1
        return c.most_common()

    def _completed_tasks_sorted(self) -> List[Task]:
        """本月已完成/提前完成的任务,按完成时间排序"""
        out = []
        for t in self.month_tasks:
            if t.get_status() in (COMPLETED, EARLY):
                out.append(t)
        out.sort(key=lambda x: x.completed_at or x.due_at or "")
        return out

    # =================== 渲染 ===================
    def generate_html(self) -> str:
        s = self._stats()
        daily = self._daily_completion()
        prio = self._priority_distribution()
        cats = self._category_distribution()
        tasks_done = self._completed_tasks_sorted()

        # 月份名
        month_zh = ["", "1月", "2月", "3月", "4月", "5月", "6月",
                    "7月", "8月", "9月", "10月", "11月", "12月"]
        month_label = f"{self.year} 年 {month_zh[self.month]}"

        return HTML_TEMPLATE.format(
            month_label=month_label,
            year=self.year,
            month=self.month,
            total=s["total"],
            completed=s["completed"],
            early=s["early"],
            overdue=s["overdue"],
            rate=f"{s['rate']:.1f}",
            avg=f"{s['avg']:.2f}",
            days=s["days"],
            daily_bars=self._render_daily_bars(daily),
            priority_svg=self._render_priority_svg(prio, s["total"]),
            priority_legend=self._render_priority_legend(prio),
            category_bars=self._render_category_bars(cats),
            task_rows=self._render_task_rows(tasks_done),
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

    def _render_daily_bars(self, daily: List[int]) -> str:
        """每日完成柱状图:横排 30/31 个柱"""
        if not daily:
            return '<div class="empty">本月暂无数据</div>'
        max_v = max(daily) if max(daily) > 0 else 1
        bars = []
        for i, v in enumerate(daily):
            h = (v / max_v) * 100 if max_v else 0
            bars.append(
                f'<div class="day-bar" style="height:{h:.1f}%">'
                f'<span class="lbl">{i + 1}</span>'
                f'<span class="val">{v}</span>'
                f'</div>'
            )
        return "\n".join(bars)

    def _render_priority_svg(self, prio: List[Tuple[int, int]], total: int) -> str:
        """优先级分布 — SVG 圆环图"""
        if total == 0:
            return '<div class="empty">本月暂无任务</div>'
        # 圆环
        cx, cy, r_outer, r_inner = 100, 100, 80, 50
        segs = []
        cur_angle = -90  # 从顶部开始
        for prio_lvl, cnt in prio:
            if cnt == 0:
                continue
            angle = cnt / total * 360
            end_angle = cur_angle + angle
            color = PRIORITY_COLORS.get(prio_lvl, "#999")
            seg = _arc_path(cx, cy, r_outer, r_inner, cur_angle, end_angle)
            segs.append(f'<path d="{seg}" fill="{color}" />')
            cur_angle = end_angle
        # 中心文字
        return (
            f'<svg viewBox="0 0 200 200" class="pie-svg">'
            f'{"".join(segs)}'
            f'<text x="100" y="92" class="pie-num">{total}</text>'
            f'<text x="100" y="118" class="pie-lbl">总任务</text>'
            f'</svg>'
        )

    def _render_priority_legend(self, prio: List[Tuple[int, int]]) -> str:
        """优先级图例"""
        items = []
        for prio_lvl, cnt in prio:
            color = PRIORITY_COLORS.get(prio_lvl, "#999")
            label = PRIORITY_LABELS.get(prio_lvl, "?")
            items.append(
                f'<span class="legend-item">'
                f'<span class="dot" style="background:{color}"></span>'
                f'{label} <b>{cnt}</b>'
                f'</span>'
            )
        return " ".join(items) if items else '<span class="empty">无</span>'

    def _render_category_bars(self, cats: List[Tuple[str, int]]) -> str:
        """分类分布 — 横向柱图"""
        if not cats:
            return '<div class="empty">本月无完成的任务</div>'
        max_v = max((c for _, c in cats), default=1) or 1
        rows = []
        for i, (cat, cnt) in enumerate(cats):
            color = _CATEGORY_PALETTE[i % len(_CATEGORY_PALETTE)]
            w = (cnt / max_v) * 100
            rows.append(
                f'<div class="cat-row">'
                f'<span class="cat-name">{_html_escape(cat)}</span>'
                f'<div class="cat-bar-wrap">'
                f'<div class="cat-bar" style="width:{w:.1f}%;background:{color}"></div>'
                f'</div>'
                f'<span class="cat-count">{cnt}</span>'
                f'</div>'
            )
        return "\n".join(rows)

    def _render_task_rows(self, tasks: List[Task]) -> str:
        """完成任务清单(表格)"""
        if not tasks:
            return '<tr><td colspan="4" class="empty">本月无完成的任务</td></tr>'
        rows = []
        for i, t in enumerate(tasks, 1):
            title = _html_escape(t.title)
            cat = _html_escape(t.category or "默认")
            st = t.get_status()
            st_label = STATUS_LABELS.get(st, st)
            st_color = "#1B5E20" if st == COMPLETED else "#F57F17"
            prio_lvl = t.priority
            prio_color = PRIORITY_COLORS.get(prio_lvl, "#999")
            prio_label = PRIORITY_LABELS.get(prio_lvl, "?")
            # 完成时间
            done_at = t.completed_at or ""
            if done_at:
                try:
                    done_str = datetime.fromisoformat(done_at).strftime("%m-%d %H:%M")
                except Exception:
                    done_str = done_at[:16]
            else:
                done_str = "-"
            rows.append(
                f'<tr>'
                f'<td class="idx">{i}</td>'
                f'<td class="title">{title}</td>'
                f'<td class="cat">{cat}</td>'
                f'<td class="prio" style="color:{prio_color}">● {prio_label}</td>'
                f'<td class="status" style="color:{st_color}">{st_label}</td>'
                f'<td class="time">{done_str}</td>'
                f'</tr>'
            )
        return "\n".join(rows)


def _html_escape(s: str) -> str:
    """HTML 转义(避免任务标题里有 < > & 破坏报告)"""
    if not s:
        return ""
    return (s.replace("&", "&amp;")
             .replace("<", "&lt;")
             .replace(">", "&gt;")
             .replace('"', "&quot;"))


def _arc_path(cx: float, cy: float, r_outer: float, r_inner: float,
              start_angle: float, end_angle: float) -> str:
    """画圆环一段(角度单位:度,0=右,顺时针)"""
    import math
    a0 = math.radians(start_angle)
    a1 = math.radians(end_angle)
    # 外圆
    x0_o = cx + r_outer * math.cos(a0)
    y0_o = cy + r_outer * math.sin(a0)
    x1_o = cx + r_outer * math.cos(a1)
    y1_o = cy + r_outer * math.sin(a1)
    # 内圆
    x0_i = cx + r_inner * math.cos(a0)
    y0_i = cy + r_inner * math.sin(a0)
    x1_i = cx + r_inner * math.cos(a1)
    y1_i = cy + r_inner * math.sin(a1)
    large = 1 if (end_angle - start_angle) > 180 else 0
    return (
        f"M {x0_o:.2f} {y0_o:.2f} "
        f"A {r_outer} {r_outer} 0 {large} 1 {x1_o:.2f} {y1_o:.2f} "
        f"L {x1_i:.2f} {y1_i:.2f} "
        f"A {r_inner} {r_inner} 0 {large} 0 {x0_i:.2f} {y0_i:.2f} Z"
    )


# ============ HTML 模板 ============
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>DayPlan 月度回顾 - {month_label}</title>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  font-family: -apple-system, "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
  background: linear-gradient(135deg, #FFF3E0 0%, #FFE0B2 100%);
  color: #263238;
  padding: 24px;
  min-height: 100vh;
  line-height: 1.5;
}}
.container {{
  max-width: 960px;
  margin: 0 auto;
  background: #FFFFFF;
  border-radius: 16px;
  box-shadow: 0 4px 24px rgba(0,0,0,0.08);
  padding: 32px 36px;
}}
header {{
  text-align: center;
  margin-bottom: 32px;
  padding-bottom: 20px;
  border-bottom: 2px solid #FFE0B2;
}}
h1 {{
  font-size: 28px;
  color: #E64A19;
  margin-bottom: 6px;
  letter-spacing: 1px;
}}
.subtitle {{
  color: #90A4AE;
  font-size: 13px;
}}

/* KPI 4 卡 */
.kpis {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 28px;
}}
.kpi {{
  background: linear-gradient(135deg, #FFF8E1 0%, #FFE0B2 100%);
  border: 1px solid #FFCC80;
  border-radius: 12px;
  padding: 18px 14px;
  text-align: center;
}}
.kpi .num {{
  font-size: 30px;
  font-weight: 800;
  color: #E64A19;
  line-height: 1.1;
}}
.kpi .lbl {{
  color: #5D4037;
  font-size: 12px;
  margin-top: 6px;
  font-weight: 600;
}}

/* 区块 */
section {{
  margin-bottom: 28px;
  padding: 20px 22px;
  background: #FAFAFA;
  border-radius: 12px;
  border: 1px solid #ECEFF1;
}}
section h2 {{
  font-size: 17px;
  color: #BF360C;
  margin-bottom: 14px;
  padding-left: 8px;
  border-left: 4px solid #FF8A65;
}}

/* 每日柱状图 */
.daily-chart {{
  display: flex;
  align-items: flex-end;
  height: 160px;
  gap: 3px;
  padding: 8px 4px 24px 4px;
  border-bottom: 1px solid #ECEFF1;
  position: relative;
}}
.day-bar {{
  flex: 1;
  min-width: 6px;
  background: linear-gradient(180deg, #FF8A65 0%, #FFAB91 100%);
  border-radius: 3px 3px 0 0;
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  align-items: center;
}}
.day-bar .lbl {{
  position: absolute;
  bottom: -18px;
  font-size: 9px;
  color: #90A4AE;
}}
.day-bar .val {{
  position: absolute;
  top: -16px;
  font-size: 9px;
  color: #E64A19;
  font-weight: 700;
}}

/* 优先级饼图 */
.priority-row {{
  display: flex;
  align-items: center;
  gap: 24px;
}}
.pie-svg {{
  width: 180px;
  height: 180px;
  flex-shrink: 0;
}}
.pie-num {{
  text-anchor: middle;
  font-size: 28px;
  font-weight: 800;
  fill: #E64A19;
}}
.pie-lbl {{
  text-anchor: middle;
  font-size: 12px;
  fill: #5D4037;
}}
.legend {{
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 14px;
}}
.legend-item {{
  display: flex;
  align-items: center;
  gap: 8px;
}}
.legend-item .dot {{
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 50%;
}}
.legend-item b {{
  margin-left: 4px;
  color: #E64A19;
}}

/* 分类柱图 */
.cat-row {{
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
  font-size: 13px;
}}
.cat-name {{
  width: 80px;
  text-align: right;
  color: #5D4037;
  font-weight: 600;
}}
.cat-bar-wrap {{
  flex: 1;
  height: 18px;
  background: #ECEFF1;
  border-radius: 9px;
  overflow: hidden;
}}
.cat-bar {{
  height: 100%;
  border-radius: 9px;
  transition: width 0.3s;
}}
.cat-count {{
  width: 30px;
  text-align: left;
  color: #E64A19;
  font-weight: 700;
}}

/* 任务清单 */
table {{
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}}
th, td {{
  padding: 8px 6px;
  text-align: left;
  border-bottom: 1px solid #ECEFF1;
}}
th {{
  background: #FFF3E0;
  color: #BF360C;
  font-weight: 700;
}}
td.idx {{ width: 32px; text-align: center; color: #90A4AE; }}
td.title {{ font-weight: 500; }}
td.prio, td.status {{ white-space: nowrap; font-weight: 600; }}
td.time {{ color: #78909C; white-space: nowrap; }}
tr:hover td {{ background: #FFF8E1; }}

/* 杂项 */
.empty {{
  text-align: center;
  color: #B0BEC5;
  padding: 24px 0;
  font-style: italic;
}}
footer {{
  text-align: center;
  margin-top: 24px;
  color: #90A4AE;
  font-size: 11px;
}}

/* 响应式 */
@media (max-width: 720px) {{
  .kpis {{ grid-template-columns: repeat(2, 1fr); }}
  .priority-row {{ flex-direction: column; }}
  .container {{ padding: 18px; }}
}}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>📊 {month_label} 回顾</h1>
    <div class="subtitle">DayPlan - 你的工作计划小助手</div>
  </header>

  <!-- KPI 4 卡 -->
  <div class="kpis">
    <div class="kpi">
      <div class="num">{total}</div>
      <div class="lbl">总任务数</div>
    </div>
    <div class="kpi">
      <div class="num">{completed}</div>
      <div class="lbl">已完成</div>
    </div>
    <div class="kpi">
      <div class="num">{rate}%</div>
      <div class="lbl">完成率</div>
    </div>
    <div class="kpi">
      <div class="num">{avg}</div>
      <div class="lbl">日均完成</div>
    </div>
  </div>

  <!-- 每日完成趋势 -->
  <section>
    <h2>📈 每日完成趋势</h2>
    <div class="daily-chart">
      {daily_bars}
    </div>
  </section>

  <!-- 优先级分布 -->
  <section>
    <h2>🎯 优先级分布</h2>
    <div class="priority-row">
      {priority_svg}
      <div class="legend">
        {priority_legend}
      </div>
    </div>
  </section>

  <!-- 分类分布 -->
  <section>
    <h2>📂 分类完成排行</h2>
    {category_bars}
  </section>

  <!-- 任务清单 -->
  <section>
    <h2>✅ 本月已完成任务</h2>
    <table>
      <thead>
        <tr>
          <th>#</th>
          <th>标题</th>
          <th>分类</th>
          <th>优先级</th>
          <th>状态</th>
          <th>完成时间</th>
        </tr>
      </thead>
      <tbody>
        {task_rows}
      </tbody>
    </table>
  </section>

  <footer>
    报告生成于 {generated_at} · 由 DayPlan 制作
  </footer>
</div>
</body>
</html>
"""
