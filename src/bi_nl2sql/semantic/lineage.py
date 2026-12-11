from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class LineageNode:
    node_id: str
    node_type: str  # metric | table | column | dashboard
    name: str
    metadata: dict = field(default_factory=dict)


@dataclass
class LineageEdge:
    source: str
    target: str
    relation: str = "depends_on"


class LineageGraph:
    def __init__(self) -> None:
        self.nodes: dict[str, LineageNode] = {}
        self.edges: list[LineageEdge] = []

    def add_node(self, node: LineageNode) -> None:
        self.nodes[node.node_id] = node

    def add_edge(self, edge: LineageEdge) -> None:
        self.edges.append(edge)

    def upstream(self, node_id: str) -> list[str]:
        result, frontier = [], [node_id]
        while frontier:
            current = frontier.pop()
            for edge in self.edges:
                if edge.target == current:
                    if edge.source not in result:
                        result.append(edge.source)
                        frontier.append(edge.source)
        return result

    def downstream(self, node_id: str) -> list[str]:
        result, frontier = [], [node_id]
        while frontier:
            current = frontier.pop()
            for edge in self.edges:
                if edge.source == current:
                    if edge.target not in result:
                        result.append(edge.target)
                        frontier.append(edge.target)
        return result

    def impact(self, node_id: str) -> dict:
        return {"node": node_id, "upstream": self.upstream(node_id), "downstream": self.downstream(node_id)}