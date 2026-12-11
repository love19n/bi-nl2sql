from __future__ import annotations

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class JoinRelation:
    left_table: str
    left_column: str
    right_table: str
    right_column: str


class JoinGraph:
    def __init__(self) -> None:
        self.relations: list[JoinRelation] = []

    def add(self, relation: JoinRelation) -> None:
        self.relations.append(relation)

    def neighbors(self, table: str) -> list[tuple[str, JoinRelation]]:
        result = []
        for relation in self.relations:
            if relation.left_table == table:
                result.append((relation.right_table, relation))
            elif relation.right_table == table:
                result.append((relation.left_table, relation))
        return result

    def shortest_path(self, start: str, end: str, max_depth: int = 3) -> list[JoinRelation]:
        queue = deque([(start, [])])
        visited = {start}
        while queue:
            current, path = queue.popleft()
            if len(path) > max_depth:
                continue
            if current == end:
                return path
            for neighbor, relation in self.neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [relation]))
        return []

    def bridge_tables(self, tables: list[str], max_depth: int = 3) -> list[JoinRelation]:
        if len(tables) <= 1:
            return []
        result: list[JoinRelation] = []
        base = tables[0]
        for table in tables[1:]:
            result.extend(self.shortest_path(base, table, max_depth))
        return result