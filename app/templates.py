"""任务模板库 - V2.4 预置 10 套常用模板"""
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import List, Optional

from .models import Task


@dataclass
class TaskTemplateItem:
    """模板内的一个子任务"""
    title: str
    hour: int
    minute: int = 0
    description: str = ""
    reminder_minutes: int = 10


@dataclass
class TaskTemplate:
    """一套模板(可生成多个相关任务)"""
    key: str
    name: str
    emoji: str
    description: str
    category: str
    items: List[TaskTemplateItem] = field(default_factory=list)
    repeat_rule: str = ""          # "daily" / "weekly:1,3,5" / "monthly:1" / "weekly:2,4,6"
    # 重复到:今天 + 默认 90 天(用户导入后可改)
    repeat_until_days: int = 90

    def repeat_summary(self) -> str:
        """人类可读的重复规则描述"""
        if not self.repeat_rule:
            return "一次性"
        if self.repeat_rule == "daily":
            return "🔁 每天"
        if self.repeat_rule.startswith("weekly:"):
            wd_map = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "日"}
            days = self.repeat_rule.split(":", 1)[1]
            try:
                wds = [wd_map[int(x)] for x in days.split(",") if x.strip().isdigit() and int(x) in wd_map]
                return f"🔁 每周 {'/'.join(wds) if wds else '?'}"
            except Exception:
                return "🔁 每周"
        if self.repeat_rule.startswith("monthly:"):
            ds = self.repeat_rule.split(":", 1)[1]
            return f"🔁 每月 {ds} 号"
        return "🔁 自定义"


# ===== 10 套预置模板 =====

TEMPLATES: List[TaskTemplate] = [
    # 1. 晨间习惯
    TaskTemplate(
        key="morning_routine",
        name="晨间习惯",
        emoji="🌅",
        description="每天 7-8 点的 4 件固定事,开启高效一天",
        category="个人成长",
        repeat_rule="daily",
        items=[
            TaskTemplateItem("起床喝杯温水", 7, 0, "唤醒肠胃,补充水分"),
            TaskTemplateItem("晨间拉伸 10 分钟", 7, 15, "舒展身体,告别僵硬"),
            TaskTemplateItem("吃丰盛早餐", 7, 30, "蛋白质 + 碳水 + 水果"),
            TaskTemplateItem("列出今天 3 件最重要的事", 7, 45, "聚焦关键结果"),
        ],
    ),
    # 2. 健身打卡
    TaskTemplate(
        key="fitness_checkin",
        name="健身打卡",
        emoji="💪",
        description="每周一三五的运动计划,练出好身材",
        category="健康",
        repeat_rule="weekly:1,3,5",
        items=[
            TaskTemplateItem("晨跑 / 跳绳 30 分钟", 7, 0, "热身 5 分钟 + 主训练"),
            TaskTemplateItem("力量训练 45 分钟", 19, 0, "胸/背/腿/肩 循环"),
            TaskTemplateItem("拉伸放松 15 分钟", 20, 0, "避免肌肉酸痛"),
        ],
    ),
    # 3. 周会复盘
    TaskTemplate(
        key="weekly_review",
        name="周会复盘",
        emoji="📊",
        description="每周五下班前,梳理本周 + 规划下周",
        category="工作",
        repeat_rule="weekly:5",
        items=[
            TaskTemplateItem("周会准备:整理本周进展", 17, 0, "完成项 / 卡点 / 数据"),
            TaskTemplateItem("写本周复盘(3 件收获 + 1 件改进)", 17, 30, "记录经验,持续迭代"),
        ],
    ),
    # 4. 买菜清单
    TaskTemplate(
        key="grocery",
        name="买菜清单",
        emoji="🛒",
        description="每周三次采购,保证新鲜不浪费",
        category="生活",
        repeat_rule="weekly:2,4,6",
        items=[
            TaskTemplateItem("去超市采购食材", 18, 0, "蔬菜水果 + 肉蛋奶"),
        ],
    ),
    # 5. 阅读时光
    TaskTemplate(
        key="reading_time",
        name="阅读时光",
        emoji="📚",
        description="每天睡前 30 分钟,坚持读完一本书",
        category="个人成长",
        repeat_rule="daily",
        items=[
            TaskTemplateItem("阅读 30 分钟", 22, 0, "纸质书 / 微信读书 / Kindle"),
        ],
    ),
    # 6. 家庭日
    TaskTemplate(
        key="family_day",
        name="家庭日",
        emoji="👨‍👩‍👧",
        description="周日专属,高质量陪伴家人",
        category="生活",
        repeat_rule="weekly:7",
        items=[
            TaskTemplateItem("全家一起做早餐", 10, 0, "分工合作,享受过程"),
            TaskTemplateItem("家庭户外活动", 14, 0, "公园 / 爬山 / 骑行"),
        ],
    ),
    # 7. 财务记账
    TaskTemplate(
        key="finance_log",
        name="财务记账",
        emoji="💰",
        description="每月 1 号,回顾上月 + 规划本月预算",
        category="财务",
        repeat_rule="monthly:1",
        items=[
            TaskTemplateItem("记账 & 复盘上月收支", 21, 0, "导出账单 + 分类汇总"),
        ],
    ),
    # 8. 项目复盘
    TaskTemplate(
        key="project_status",
        name="项目状态更新",
        emoji="🗂",
        description="每周五更新在做的项目状态",
        category="工作",
        repeat_rule="weekly:5",
        items=[
            TaskTemplateItem("更新项目看板 / 文档进度", 18, 0, "让团队随时知道进展"),
        ],
    ),
    # 9. 学习英语
    TaskTemplate(
        key="english_study",
        name="英语学习",
        emoji="🇬🇧",
        description="每天 30 分钟,半年后跟老外聊天无障碍",
        category="学习",
        repeat_rule="daily",
        items=[
            TaskTemplateItem("背单词 / 练听力 30 分钟", 21, 0, "百词斩 + 每日英语听力"),
        ],
    ),
    # 10. 健康饮食
    TaskTemplate(
        key="healthy_diet",
        name="健康饮食",
        emoji="🥗",
        description="每天两顿正餐,告别外卖",
        category="健康",
        repeat_rule="daily",
        items=[
            TaskTemplateItem("健康午餐(自带便当 / 轻食)", 12, 0, "蛋白质 + 蔬菜 + 主食"),
            TaskTemplateItem("健康晚餐(少油少盐)", 18, 0, "7 分饱即可"),
        ],
    ),
]


# ===== 工具函数 =====

def get_template(key: str) -> Optional[TaskTemplate]:
    """根据 key 查模板,找不到返回 None"""
    for t in TEMPLATES:
        if t.key == key:
            return t
    return None


def apply_template(template: TaskTemplate, today: Optional[date] = None) -> List[Task]:
    """
    把模板展开成 Task 对象列表
    - 每个 item 一个 Task
    - 所有 item 用同一重复规则
    - 首次 due_at = today + hour:minute
    - repeat_until = today + repeat_until_days
    """
    if today is None:
        today = datetime.now().date()

    tasks: List[Task] = []
    repeat_until_iso = (today + timedelta(days=template.repeat_until_days)).isoformat()

    for item in template.items:
        t = Task()
        t.title = item.title
        t.category = template.category
        t.description = item.description
        t.reminder_minutes = item.reminder_minutes
        t.due_at = datetime(
            today.year, today.month, today.day,
            item.hour, item.minute
        ).isoformat(timespec="seconds")
        t.repeat_rule = template.repeat_rule
        t.repeat_until = repeat_until_iso if template.repeat_rule else ""
        tasks.append(t)

    return tasks
