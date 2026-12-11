from __future__ import annotations

from enum import Enum
from typing import Dict, Set


class TaskState(str, Enum):
    CREATED = "created"
    PARSING = "parsing"
    ROUTING = "routing"
    RETRIEVING = "retrieving"
    GENERATING = "generating"
    VALIDATING = "validating"
    EXECUTING = "executing"
    FORMATTING = "formatting"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


ALLOWED: Dict[TaskState, Set[TaskState]] = {
    TaskState.CREATED: {TaskState.PARSING, TaskState.CANCELLED},
    TaskState.PARSING: {TaskState.ROUTING, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.ROUTING: {TaskState.RETRIEVING, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.RETRIEVING: {TaskState.GENERATING, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.GENERATING: {TaskState.VALIDATING, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.VALIDATING: {TaskState.EXECUTING, TaskState.GENERATING, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.EXECUTING: {TaskState.FORMATTING, TaskState.GENERATING, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.FORMATTING: {TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED},
    TaskState.COMPLETED: set(),
    TaskState.FAILED: set(),
    TaskState.CANCELLED: set(),
}


class InvalidTransition(RuntimeError):
    pass


class TaskStateMachine:
    def __init__(self, state: TaskState = TaskState.CREATED) -> None:
        self.state = state

    def transition(self, next_state: TaskState) -> TaskState:
        if next_state not in ALLOWED[self.state]:
            raise InvalidTransition(f"{self.state.value} -> {next_state.value} is not allowed")
        self.state = next_state
        return self.state