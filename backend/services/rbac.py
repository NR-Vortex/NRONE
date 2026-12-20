from sqlalchemy import select

from backend.models.access_control import AdminAssignment, AdminPermission, AdminRole, AdminRolePermission

DEFAULT_PERMISSIONS = (
    "users.view", "users.edit", "users.ban", "payments.view", "payments.approve",
    "payments.reject", "servers.view", "servers.manage", "products.view",
    "products.manage", "orders.view", "orders.manage", "settings.manage",
    "audit.view", "roles.manage", "settings.view", "users.manage",
    "payments.manage", "panels.view", "panels.manage", "tickets.view",
    "tickets.manage", "reports.view",
)


async def has_permission(session, telegram_id: int, permission: str) -> bool:
    query = (
        select(AdminAssignment.id)
        .join(AdminRole, AdminRole.id == AdminAssignment.role_id)
        .join(AdminRolePermission, AdminRolePermission.role_id == AdminRole.id)
        .join(AdminPermission, AdminPermission.id == AdminRolePermission.permission_id)
        .where(
            AdminAssignment.telegram_id == telegram_id,
            AdminAssignment.is_active.is_(True),
            AdminPermission.code == permission,
        )
    )
    return await session.scalar(query) is not None


async def seed_rbac(session, owner_ids: list[int]) -> None:
    permissions = {}
    for code in DEFAULT_PERMISSIONS:
        row = await session.scalar(select(AdminPermission).where(AdminPermission.code == code))
        if row is None:
            row = AdminPermission(code=code, description=code)
            session.add(row)
            await session.flush()
        permissions[code] = row
    role = await session.scalar(select(AdminRole).where(AdminRole.name == "Super Admin"))
    if role is None:
        role = AdminRole(name="Super Admin", description="دسترسی کامل", is_system=True)
        session.add(role)
        await session.flush()
    existing = {x.permission_id for x in (await session.execute(select(AdminRolePermission).where(AdminRolePermission.role_id == role.id))).scalars()}
    for permission in permissions.values():
        if permission.id not in existing:
            session.add(AdminRolePermission(role_id=role.id, permission_id=permission.id))
    for telegram_id in owner_ids:
        assignment = await session.scalar(select(AdminAssignment).where(AdminAssignment.telegram_id == telegram_id, AdminAssignment.role_id == role.id))
        if assignment is None:
            session.add(AdminAssignment(telegram_id=telegram_id, role_id=role.id))
