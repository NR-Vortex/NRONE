from .menu import router as admin_router
from .users import router as admin_users_router
from .products import router as admin_products_router
from .vpn import router as admin_vpn_router
from .support import router as admin_support_router

__all__ = [
    "admin_router",
    "admin_users_router",
    "admin_products_router",
    "admin_vpn_router",
    "admin_support_router",
]
