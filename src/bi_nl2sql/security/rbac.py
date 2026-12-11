from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Permission:
    resource: str
    action: str


@dataclass
class Role:
    name: str
    permissions: set[Permission] = field(default_factory=set)


class RBACEngine:
    def __init__(self) -> None:
        self.roles: dict[str, Role] = {}

    def add_role(self, role: Role) -> None:
        self.roles[role.name] = role

    def allowed(self, roles: list[str], resource: str, action: str) -> bool:
        for role_name in roles:
            role = self.roles.get(role_name)
            if not role:
                continue
            for permission in role.permissions:
                if permission.resource in {"*", resource} and permission.action in {"*", action}:
                    return True
        return False

    def require(self, roles: list[str], resource: str, action: str) -> None:
        if not self.allowed(roles, resource, action):
            raise PermissionError(f"缺少权限: {resource}:{action}")