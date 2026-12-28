from src.workflow.scope import visible


def test_only_task_scope():
    rows = [{"id": "a", "scope": "task"}, {"id": "b", "scope": "project"}]
    assert [r["id"] for r in visible(rows)] == ["a"], "scope leaked"
