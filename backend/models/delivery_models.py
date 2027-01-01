"""第二阶段：结账意向、事件流水及预约；不储存卡片信息和支付密钥。"""
from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint, Column, String, Integer, BigInteger, Boolean, Text, DateTime
from backend.models.db_models import Base


class BillingOrder(Base):
    __tablename__ = "billing_orders"
    id = Column(String(32), primary_key=True)
    org_id = Column(Integer, nullable=False, index=True)
    open_org = Column(Integer, unique=True)
    customer = Column(String(255), nullable=False)
    subscription = Column(String(255), unique=True)
    checkout = Column(String(255), unique=True)
    plan = Column(String(32), nullable=False)
    price = Column(String(255), nullable=False)
    amount = Column(Integer, nullable=False)
    status = Column(String(32), nullable=False)
    created = Column(BigInteger, nullable=False)
    paid_until = Column(BigInteger, nullable=False, default=0)
    cancel_pending = Column(Boolean, nullable=False, default=False)
    changed = Column(BigInteger, nullable=False, default=0)
    failed_until = Column(BigInteger, nullable=False, default=0)


class BillingEvent(Base):
    __tablename__ = "billing_events"
    id = Column(String(255), primary_key=True)
    kind = Column(String(80), nullable=False)
    order_id = Column(String(32), index=True)
    invoice = Column(String(255))
    live_mode = Column(Boolean)
    payment_intent = Column(String(255))
    refunded = Column(Integer)
    reviewed_at = Column(BigInteger)
    review_note = Column(String(255))
    minutes = Column(Integer)
    hourly_cny_minor = Column(Integer)
    direct_cny_minor = Column(Integer)
    finance_ref = Column(String(120), unique=True)
    receipt = Column(String(255), unique=True)
    amount = Column(Integer)
    currency = Column(String(16))
    created = Column(BigInteger, nullable=False)
    outcome = Column(String(64), nullable=False)


class DiagnosisBooking(Base):
    __tablename__ = "diagnosis_bookings"
    id = Column(String(32), primary_key=True)
    fingerprint = Column(String(64), nullable=False, unique=True)
    website = Column(String(500), nullable=False)
    brand = Column(String(150), nullable=False)
    question = Column(Text, nullable=False)
    email = Column(String(254))
    created_at = Column(DateTime(timezone=True), nullable=False)


class DiagnosisBookingGuard(Base):
    """One aggregate admission row, containing no caller identity or request content."""
    __tablename__ = "diagnosis_booking_guard"
    id = Column(Integer, primary_key=True)
    minute_window = Column(BigInteger, nullable=False)
    minute_count = Column(Integer, nullable=False)
    day_window = Column(BigInteger, nullable=False)
    day_count = Column(Integer, nullable=False)
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_diagnosis_guard_singleton"),
        CheckConstraint(
            "minute_window >= 0 AND minute_count >= 0 AND day_window >= 0 AND day_count >= 0",
            name="ck_diagnosis_guard_nonnegative",
        ),
    )


class ProductFeedback(Base):
    __tablename__ = "product_feedback"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    request_id = Column(String(64), nullable=False)
    source = Column(String(16), nullable=False)
    rating = Column(Integer)
    message = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("user_id", "request_id", name="uq_product_feedback_request"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_product_feedback_rating"),
    )


class OperationsEvent(Base):
    """Internal follow-up log. Never mutates the source task or its entitlements."""
    __tablename__ = "operations_events"
    id = Column(Integer, primary_key=True)
    kind = Column(String(16), nullable=False)
    target = Column(Integer, nullable=False)
    revision = Column(Integer, nullable=False)
    state = Column(String(16), nullable=False)
    note = Column(String(500), nullable=False)
    operator = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(DateTime(timezone=True), nullable=False)
    __table_args__ = (
        UniqueConstraint("kind", "target", "revision", name="uq_ops_event_revision"),
        CheckConstraint("state IN ('working','closed','open')", name="ck_ops_event_state"),
    )
