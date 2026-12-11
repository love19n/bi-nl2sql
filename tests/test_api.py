from __future__ import annotations

from bi_nl2sql.core.state_machine import TaskState, TaskStateMachine
from bi_nl2sql.security.rbac import Permission, RBACEngine, Role


def test_state_machine_transition() -> None:
    machine = TaskStateMachine()
    machine.transition(TaskState.PARSING)
    machine.transition(TaskState.ROUTING)
    assert machine.state == TaskState.ROUTING


def test_rbac() -> None:
    engine = RBACEngine()
    engine.add_role(Role("analyst", {Permission("query", "run")}))
    assert engine.allowed(["analyst"], "query", "run") is True
    assert engine.allowed(["analyst"], "admin", "write") is False