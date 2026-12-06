"""ORM model package.

Importing model modules here ensures they register their tables on
`Base.metadata`, which Alembic autogenerate relies on.
"""

from app.models.product import Product, ProductCategory  # noqa: F401
from app.models.shopping_session import ShoppingSession, SessionStatus
from app.models.cart import Cart, CartItem, CartStatus
from app.models.approval import Approval, ApprovalStatus
from app.models.audit_event import (
    AuditActorType,
    AuditEvent,
    AuditEventType,
)
from app.models.order import Order, OrderStatus
from app.models.growth import (  # noqa: F401
    AbandonedCart,
    AbandonedCartItem,
    Customer,
    CustomerMemory,
    CustomerOrder,
    FollowUpHistory,
    OutboundMessage,
    WorkerEvent,
    WorkerRun,
    WorkerTask,
)