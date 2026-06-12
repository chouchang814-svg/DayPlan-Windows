"""V3.2.3 用户自定义任务模板 - 单元测试

覆盖:
  1. UserTemplateItem / UserTemplate dataclass 序列化往返
  2. UserTemplateStore 增删改查
  3. 文件持久化(写盘 → 重启 → 加载回来)
  4. apply_to() 生成 Task 列表,due_at/category/repeat 正确
  5. 重复规则摘要 repeat_summary
  6. 导入/导出 JSON
  7. 边界:id 冲突、空模板拒绝、损坏文件恢复
"""
import os
import sys
import json
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, r"C:\Users\Administrator\AI-Workspace\projects\dayplan")

from PySide6.QtWidgets import QApplication
_app = QApplication.instance() or QApplication(sys.argv)

# 临时替换 data_dir,避免污染真实数据
import app.storage as storage_mod
_orig_data_dir = storage_mod.data_dir
TEST_DIR = Path(tempfile.mkdtemp(prefix="dayplan_test_"))
storage_mod.data_dir = lambda: TEST_DIR


def _restore_data_dir():
    storage_mod.data_dir = _orig_data_dir


# ============ 测试 1: UserTemplateItem 序列化 ============
def test_item_serialization():
    from app.user_templates import UserTemplateItem
    it = UserTemplateItem("读书", hour=22, minute=30, description="睡前")
    d = it.to_dict()
    assert d == {"title": "读书", "hour": 22, "minute": 30, "description": "睡前"}
    it2 = UserTemplateItem.from_dict(d)
    assert it2.title == "读书"
    assert it2.hour == 22
    assert it2.minute == 30


# ============ 测试 2: UserTemplate 序列化 ============
def test_template_serialization():
    from app.user_templates import UserTemplate, UserTemplateItem
    t = UserTemplate(
        name="晨间流程",
        emoji="🌅",
        description="早起的事",
        category="个人成长",
        items=[
            UserTemplateItem("喝水", 7, 0),
            UserTemplateItem("跑步", 7, 30, "晨跑 30 分钟"),
        ],
        repeat_rule="daily",
    )
    d = t.to_dict()
    assert d["name"] == "晨间流程"
    assert d["emoji"] == "🌅"
    assert len(d["items"]) == 2
    # 往返
    t2 = UserTemplate.from_dict(d)
    assert t2.name == "晨间流程"
    assert t2.id == t.id
    assert len(t2.items) == 2
    assert t2.items[1].title == "跑步"
    assert t2.repeat_rule == "daily"


# ============ 测试 3: Store 增删改查 ============
def test_store_crud():
    from app.user_templates import UserTemplateStore, UserTemplate, UserTemplateItem
    store = UserTemplateStore()
    # 清空
    store.clear()
    assert len(store) == 0
    # 加
    t1 = UserTemplate(
        name="晨间流程",
        items=[UserTemplateItem("喝水", 7, 0), UserTemplateItem("跑步", 7, 30)],
    )
    assert store.add(t1)
    assert len(store) == 1
    # 重复 id 不会冲掉已存在
    t1_dup = UserTemplate(
        id=t1.id,
        name="不应该添加的",
        items=[UserTemplateItem("X", 8, 0)],
    )
    store.add(t1_dup)
    # add 实际生成了新 id,所以会有 2 个
    assert len(store) == 2
    # get
    fetched = store.get(t1.id)
    assert fetched is not None
    assert fetched.name == "晨间流程"
    # update
    t1.name = "晨间流程 v2"
    assert store.update(t1)
    assert store.get(t1.id).name == "晨间流程 v2"
    # delete
    assert store.delete(t1.id)
    assert store.get(t1.id) is None
    # 删不存在的
    assert not store.delete("not_exist_id")


# ============ 测试 4: 文件持久化 ============
def test_persistence():
    from app.user_templates import UserTemplateStore, UserTemplate, UserTemplateItem
    store1 = UserTemplateStore()
    store1.clear()
    t = UserTemplate(
        name="持久化测试",
        items=[UserTemplateItem("任务 A", 9, 0), UserTemplateItem("任务 B", 10, 0)],
    )
    store1.add(t)
    # 重新构造一个 store 实例 → 应能从文件加载
    store2 = UserTemplateStore()
    assert len(store2) == 1
    assert store2.get(t.id) is not None
    assert store2.get(t.id).name == "持久化测试"
    assert len(store2.get(t.id).items) == 2


# ============ 测试 5: apply_to 生成 Task ============
def test_apply_to_generates_tasks():
    from app.user_templates import UserTemplate, UserTemplateItem
    from datetime import date
    t = UserTemplate(
        name="晨间流程",
        items=[
            UserTemplateItem("喝水", 7, 0),
            UserTemplateItem("跑步", 7, 30, "晨跑 30 分钟"),
        ],
        category="个人成长",
        repeat_rule="daily",
    )
    target = date(2026, 6, 9)
    tasks = t.apply_to(target)
    assert len(tasks) == 2
    # 任务 1
    assert tasks[0].title == "喝水"
    assert tasks[0].category == "个人成长"
    assert "2026-06-09T07:00:00" in tasks[0].due_at
    assert tasks[0].repeat_rule == "daily"
    assert tasks[0].repeat_until != ""
    # 任务 2
    assert tasks[1].title == "跑步"
    assert tasks[1].description == "晨跑 30 分钟"
    assert "2026-06-09T07:30:00" in tasks[1].due_at


# ============ 测试 6: 重复规则摘要 ============
def test_repeat_summary():
    from app.user_templates import UserTemplate
    assert UserTemplate(name="X", items=[], repeat_rule="").repeat_summary() == "一次性"
    assert UserTemplate(name="X", items=[], repeat_rule="daily").repeat_summary() == "🔁 每天"
    assert "周一" in UserTemplate(name="X", items=[], repeat_rule="weekly:1,3,5").repeat_summary()
    assert "15" in UserTemplate(name="X", items=[], repeat_rule="monthly:15").repeat_summary()
    assert UserTemplate(name="X", items=[], repeat_rule="garbage").repeat_summary() == "🔁 自定义"


# ============ 测试 7: 导入/导出 ============
def test_import_export():
    from app.user_templates import UserTemplateStore, UserTemplate, UserTemplateItem
    store1 = UserTemplateStore()
    store1.clear()
    t1 = UserTemplate(name="导出测试 1", items=[UserTemplateItem("A", 9)])
    t2 = UserTemplate(name="导出测试 2", items=[UserTemplateItem("B", 10)])
    store1.add(t1)
    store1.add(t2)
    # 导出
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json",
                                     delete=False, encoding="utf-8") as f:
        tmp = f.name
    try:
        assert store1.export_to_file(tmp)
        assert os.path.exists(tmp)
        with open(tmp, encoding="utf-8") as f:
            data = json.load(f)
        assert "templates" in data
        assert len(data["templates"]) == 2
        # 导入到新 store
        store2 = UserTemplateStore()
        store2.clear()
        added = store2.import_from_file(tmp)
        assert added == 2
        assert len(store2) == 2
        # 名字都在
        names = {t.name for t in store2.list_all()}
        assert "导出测试 1" in names
        assert "导出测试 2" in names
    finally:
        os.unlink(tmp)


# ============ 测试 8: id 冲突重生成(merge 模式下)============
def test_import_id_conflict():
    from app.user_templates import UserTemplateStore, UserTemplate, UserTemplateItem
    store = UserTemplateStore()
    store.clear()
    t = UserTemplate(name="冲突测试", items=[UserTemplateItem("A", 9)])
    store.add(t)
    original_id = t.id
    # 导出一份,再 merge 导入(不清空)→ id 冲突,应重生成
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json",
                                     delete=False, encoding="utf-8") as f:
        tmp = f.name
    try:
        store.export_to_file(tmp)
        # 不清空,直接导入
        store.import_from_file(tmp, merge=True)
        all_t = store.list_all()
        # 应该有 2 个
        assert len(all_t) == 2
        # 至少有一个 id 不是 original_id
        ids = {x.id for x in all_t}
        assert original_id in ids
        assert len(ids) == 2, f"应有 2 个不同 id, got {ids}"
    finally:
        os.unlink(tmp)


# ============ 测试 9: 损坏文件恢复 ============
def test_corrupt_file_recovery():
    from app.user_templates import UserTemplateStore
    # 写入垃圾内容
    storage_mod.data_dir().mkdir(parents=True, exist_ok=True)
    file_path = storage_mod.data_dir() / UserTemplateStore.FILE_NAME
    file_path.write_text("not a valid json {{{ ]]]", encoding="utf-8")
    # 加载不应崩
    store = UserTemplateStore()
    assert len(store) == 0, "损坏文件应清空加载"
    # 应备份原文件
    bak = file_path.with_suffix(".json.bak")
    assert bak.exists(), "应备份损坏文件"


# ============ 测试 10: 空模板拒绝 ============
def test_empty_template_rejected():
    from app.user_templates import UserTemplateStore, UserTemplate
    store = UserTemplateStore()
    store.clear()
    t = UserTemplate(name="空模板", items=[])
    assert not store.add(t), "空 items 应拒绝"
    assert len(store) == 0
    # 名字为空
    t2 = UserTemplate(name="", items=[])
    assert not store.add(t2)
    # 名字含纯空白
    t3 = UserTemplate(name="   ", items=[])
    assert not store.add(t3)


# ============ 测试 11: 一次性模板生成的 Task 没有 repeat_until ============
def test_one_time_template_no_repeat():
    from app.user_templates import UserTemplate, UserTemplateItem
    t = UserTemplate(
        name="一次性",
        items=[UserTemplateItem("做一次", 9, 0)],
        repeat_rule="",
    )
    tasks = t.apply_to()
    assert len(tasks) == 1
    assert tasks[0].repeat_rule == ""
    assert tasks[0].repeat_until == ""


# ============ main ============
def main():
    failures = 0
    tests = [
        test_item_serialization,
        test_template_serialization,
        test_store_crud,
        test_persistence,
        test_apply_to_generates_tasks,
        test_repeat_summary,
        test_import_export,
        test_import_id_conflict,
        test_corrupt_file_recovery,
        test_empty_template_rejected,
        test_one_time_template_no_repeat,
    ]
    for t in tests:
        name = t.__name__
        try:
            t()
            print(f"  ✓ {name}")
        except Exception as e:
            print(f"  ✗ {name}: {e}")
            import traceback
            traceback.print_exc()
            failures += 1
    _restore_data_dir()
    print()
    if failures == 0:
        print(f"=== V3.2.3 UserTemplates 全部 {len(tests)} 个测试 PASS ===")
        return 0
    print(f"=== {failures}/{len(tests)} 失败 ===")
    return 1


if __name__ == "__main__":
    sys.exit(main())
