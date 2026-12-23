from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from decimal import Decimal
from typing import Any, Mapping, Optional

from .enums import OrderKind, OrderStatus, WebhookEventType
from .money import parse


def _pick(body: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        value = body.get(key)
        if value is not None and value != "":
            return value
    return None


def _str(body: Mapping[str, Any], *keys: str) -> Optional[str]:
    value = _pick(body, *keys)
    return None if value is None else str(value)


def _int(body: Mapping[str, Any], *keys: str) -> Optional[int]:
    value = _pick(body, *keys)
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _bool(body: Mapping[str, Any], *keys: str) -> Optional[bool]:
    value = _pick(body, *keys)
    return value if isinstance(value, bool) else None


def _money(body: Mapping[str, Any], *keys: str) -> Optional[Decimal]:
    return parse(_pick(body, *keys))


def _when(body: Mapping[str, Any], *keys: str) -> Optional[datetime]:
    value = _pick(body, *keys)
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _list(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def card_code(card: Any) -> str:
    if isinstance(card, Mapping):
        parts = [str(card[key]) for key in ("code", "key", "serial", "pin") if card.get(key) not in (None, "")]
        return " / ".join(parts) if parts else str(dict(card))
    return str(card)


@dataclass(frozen=True)
class Balance:
    amount: Decimal
    currency: str
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Balance:
        return cls(_money(body, "balance") or Decimal("0"), _str(body, "currency") or "USD", dict(body))


@dataclass(frozen=True)
class Account:
    login: Optional[str]
    email: Optional[str]
    plan: Optional[str]
    plan_expires_at: Optional[datetime]
    plan_auto_renew: Optional[bool]
    subscription_active: Optional[bool]
    total_spent: Optional[Decimal]
    total_orders: Optional[int]
    created_at: Optional[datetime]
    last_active_at: Optional[datetime]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Account:
        summary = _map(body.get("summary"))
        return cls(
            login=_str(body, "login"),
            email=_str(body, "email"),
            plan=_str(body, "plan"),
            plan_expires_at=_when(body, "planExpiresAt", "plan_expires_at"),
            plan_auto_renew=_bool(body, "planAutoRenew", "plan_auto_renew"),
            subscription_active=_bool(body, "subscriptionActive", "subscription_active"),
            total_spent=_money(summary, "totalSpent", "total_spent"),
            total_orders=_int(summary, "totalOrders", "total_orders"),
            created_at=_when(body, "createdAt", "created_at"),
            last_active_at=_when(body, "lastActiveAt", "last_active_at"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class InputField:
    key: str
    label: Optional[str] = None
    type: str = "text"
    required: bool = True
    options: tuple[Any, ...] = ()
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> InputField:
        required = body.get("required")
        return cls(
            key=_str(body, "key", "name") or "",
            label=_str(body, "label"),
            type=_str(body, "type") or "text",
            required=required if isinstance(required, bool) else True,
            options=tuple(_list(body.get("options"))),
            raw=dict(body),
        )


@dataclass(frozen=True)
class Category:
    category_id: str
    name: str
    note: Optional[str] = None
    image_url: Optional[str] = None
    kind: Optional[str] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any], kind: Optional[str] = None) -> Category:
        return cls(
            category_id=_str(body, "category_id", "id") or "",
            name=_str(body, "name") or "",
            note=_str(body, "note"),
            image_url=_str(body, "imageurl", "image_url", "image"),
            kind=kind,
            raw=dict(body),
        )


@dataclass(frozen=True)
class CategoryPage:
    items: tuple[Category, ...]
    total: Optional[int]
    limit: Optional[int]
    next_cursor: Optional[str]
    has_more: bool

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> CategoryPage:
        meta = _map(body.get("meta"))
        kind = _str(body, "kind")
        cursor = _str(meta, "next_cursor")
        return cls(
            items=tuple(Category.from_api(i, kind) for i in _list(body.get("items")) if isinstance(i, Mapping)),
            total=_int(meta, "total"),
            limit=_int(meta, "limit"),
            next_cursor=cursor,
            has_more=bool(meta.get("has_more")) and cursor is not None,
        )


@dataclass(frozen=True)
class Offer:
    id: str
    name: str
    price: Optional[Decimal]
    stock: Optional[int] = None
    min_quantity: int = 1
    max_quantity: Optional[int] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def in_stock(self) -> bool:
        return self.stock is None or self.stock > 0

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Offer:
        return cls(
            id=_str(body, "offer_id", "card_id", "key_id", "id") or "",
            name=_str(body, "name") or "",
            price=_money(body, "price_usd", "price"),
            stock=_int(body, "stock"),
            min_quantity=_int(body, "min_order_quantity", "min_quantity") or 1,
            max_quantity=_int(body, "max_order_quantity", "max_quantity"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class Offers:
    category_id: str
    name: str
    kind: Optional[str]
    offers: tuple[Offer, ...]
    fields: tuple[InputField, ...] = ()
    note: Optional[str] = None
    image_url: Optional[str] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def get(self, offer_id: str) -> Optional[Offer]:
        return next((offer for offer in self.offers if offer.id == offer_id), None)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Offers:
        return cls(
            category_id=_str(body, "category_id") or "",
            name=_str(body, "name") or "",
            kind=_str(body, "kind"),
            offers=tuple(Offer.from_api(item) for item in _list(body.get("offers")) if isinstance(item, Mapping)),
            fields=tuple(InputField.from_api(item) for item in _list(body.get("fields")) if isinstance(item, Mapping)),
            note=_str(body, "note"),
            image_url=_str(body, "imageurl", "image_url", "image"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class ValidationGame:
    category_id: str
    name: str
    fields: tuple[InputField, ...]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> ValidationGame:
        return cls(
            category_id=_str(body, "category_id") or "",
            name=_str(body, "name") or "",
            fields=tuple(InputField.from_api(item) for item in _list(body.get("fields")) if isinstance(item, Mapping)),
            raw=dict(body),
        )


@dataclass(frozen=True)
class PlayerCheck:
    valid: Optional[bool]
    category_id: Optional[str] = None
    player_id: Optional[str] = None
    player_name: Optional[str] = None
    region: Optional[str] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> PlayerCheck:
        return cls(
            valid=_bool(body, "valid"),
            category_id=_str(body, "category_id"),
            player_id=_str(body, "player_id"),
            player_name=_str(body, "player_name"),
            region=_str(body, "region"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class SteamLogin:
    can_refill: Optional[bool]
    unverified: bool = False
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def valid(self) -> Optional[bool]:
        if self.can_refill:
            return True
        return None if self.unverified or self.can_refill is None else False

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> SteamLogin:
        return cls(_bool(body, "can_refill", "canRefill"), bool(_bool(body, "unverified")), dict(body))


@dataclass(frozen=True)
class SteamRates:
    base: str
    rates: Mapping[str, Decimal]
    updated_at: Optional[datetime] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def convert(self, usd: Decimal, currency: str) -> Optional[Decimal]:
        rate = self.rates.get(str(currency).upper())
        return None if rate is None else usd * rate

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> SteamRates:
        rates = {str(code).upper(): value for code, raw in _map(body.get("rates")).items()
                 if (value := parse(raw)) is not None}
        return cls(_str(body, "base") or "USD", rates, _when(body, "updated_at", "updatedAt"), dict(body))


@dataclass(frozen=True)
class StarsQuote:
    price_per_star: Decimal
    min_amount: int
    max_amount: int
    rates_updated_at: Optional[datetime] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def price(self, quantity: int) -> Decimal:
        return self.price_per_star * quantity

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> StarsQuote:
        return cls(
            price_per_star=_money(body, "price_per_star") or Decimal("0"),
            min_amount=_int(body, "min_amount") or 50,
            max_amount=_int(body, "max_amount") or 100000,
            rates_updated_at=_when(body, "rates_updated_at"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class PremiumPlan:
    months: int
    price: Decimal


@dataclass(frozen=True)
class PremiumQuote:
    plans: tuple[PremiumPlan, ...]
    rates_updated_at: Optional[datetime] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def plan(self, months: int) -> Optional[PremiumPlan]:
        return next((plan for plan in self.plans if plan.months == months), None)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> PremiumQuote:
        plans = []
        for item in _list(body.get("plans")):
            if not isinstance(item, Mapping):
                continue
            months, price = _int(item, "months"), _money(item, "price_usd", "price")
            if months is not None and price is not None:
                plans.append(PremiumPlan(months, price))
        return cls(tuple(plans), _when(body, "rates_updated_at"), dict(body))


@dataclass(frozen=True)
class StatusChange:
    status: OrderStatus
    at: Optional[datetime]


@dataclass(frozen=True)
class Order:
    id: str
    kind: OrderKind
    status: OrderStatus
    title: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    offer_id: Optional[str] = None
    offer_name: Optional[str] = None
    quantity: Optional[int] = None
    fields: Mapping[str, Any] = field(default_factory=dict)
    unit_price: Optional[Decimal] = None
    total: Optional[Decimal] = None
    codes: tuple[str, ...] = ()
    fail_reason: Optional[str] = None
    history: tuple[StatusChange, ...] = ()
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    idempotency_key: Optional[str] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)
    recipient: Optional[str] = None
    deadline_at: Optional[datetime] = None
    chat_required: bool = False
    chat_status: Optional[str] = None
    listed: bool = False

    @property
    def delivered(self) -> bool:
        return self.status.delivered

    @property
    def failed(self) -> bool:
        return self.status.failed

    @property
    def in_flight(self) -> bool:
        return self.status.in_flight

    @property
    def awaiting_codes(self) -> bool:
        sells_codes = self.kind in (OrderKind.GIFT_CARD, OrderKind.GAME_KEY)
        return sells_codes and self.delivered and not self.codes and not self.listed

    def with_key(self, key: Optional[str]) -> Order:
        return replace(self, idempotency_key=key)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Order:
        order = _map(body.get("order")) or body
        history = tuple(
            StatusChange(OrderStatus.of(item.get("status")), _when(item, "at"))
            for item in _list(_pick(order, "status_history", "statusHistory"))
            if isinstance(item, Mapping)
        )
        return cls(
            id=_str(order, "id", "order_id") or "",
            kind=OrderKind.of(order.get("kind")),
            status=OrderStatus.of(order.get("status")),
            title=_str(order, "title"),
            category_id=_str(order, "category_id", "game_id"),
            category_name=_str(order, "category_name"),
            offer_id=_str(order, "offer_id", "card_id", "key_id", "product_id"),
            offer_name=_str(order, "offer_name", "product_name"),
            quantity=_int(order, "quantity", "stars_quantity", "starsQuantity", "months"),
            fields=dict(_map(order.get("fields"))),
            unit_price=_money(order, "price_usd_per_unit", "price_usd_per_key", "price_usd"),
            total=_money(order, "total_usd", "chargedUsd", "charged_usd", "amountUsd"),
            codes=tuple(card_code(card) for card in (_list(order.get("cards")) or _list(order.get("keys")))
                        if card not in (None, "")),
            fail_reason=_str(order, "fail_reason", "failReason"),
            history=history,
            created_at=_when(order, "created_at", "createdAt"),
            completed_at=_when(order, "completed_at", "completedAt"),
            recipient=_str(order, "steamLogin", "telegram_username") or _str(_map(order.get("fields")), "player_id"),
            deadline_at=_when(order, "deadline_at"),
            chat_required=bool(_bool(order, "chat_required")),
            chat_status=_str(order, "chat_status"),
            raw=dict(order),
        )


@dataclass(frozen=True)
class OrderPage:
    items: tuple[Order, ...]
    total: Optional[int]
    page: int
    limit: int

    @property
    def has_more(self) -> bool:
        return self.total is not None and self.page * self.limit < self.total

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> OrderPage:
        return cls(
            items=tuple(replace(Order.from_api(item), listed=True) for item in _list(body.get("items"))
                        if isinstance(item, Mapping)),
            total=_int(body, "total"),
            page=_int(body, "page") or 1,
            limit=_int(body, "limit") or 20,
        )


@dataclass(frozen=True)
class Webhook:
    url: Optional[str]
    enabled: bool
    consecutive_failures: int = 0
    last_success_at: Optional[datetime] = None
    last_failure_at: Optional[datetime] = None
    last_failure_reason: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)
    secret: Optional[str] = field(default=None, repr=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Webhook:
        hook = _map(body.get("webhook")) or body
        return cls(
            url=_str(hook, "url"),
            enabled=bool(_bool(hook, "enabled")),
            secret=_str(hook, "secret"),
            consecutive_failures=_int(hook, "consecutive_failures") or 0,
            last_success_at=_when(hook, "last_success_at"),
            last_failure_at=_when(hook, "last_failure_at"),
            last_failure_reason=_str(hook, "last_failure_reason"),
            created_at=_when(hook, "created_at"),
            updated_at=_when(hook, "updated_at"),
            raw=dict(hook),
        )


@dataclass(frozen=True)
class WebhookEvent:
    order_id: Optional[str]
    status: OrderStatus
    order: Optional[Order]
    merchant_txn_id: Optional[str] = None
    event: Optional[str] = None
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)
    event_id: Optional[str] = None
    sent_at: Optional[datetime] = None

    @property
    def is_test(self) -> bool:
        return self.event == WebhookEventType.TEST

    @property
    def needs_lookup(self) -> bool:
        return self.order_id is not None and (self.status is OrderStatus.UNKNOWN or self.order is None)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> WebhookEvent:
        order = _map(body.get("order")) or _map(body.get("data")) or body
        if isinstance(order.get("order"), Mapping):
            order = order["order"]
        order_id = _str(order, "id", "order_id") or _str(body, "order_id", "id")
        status = OrderStatus.of(_pick(order, "status") or body.get("status"))
        parsed = Order.from_api(order) if _str(order, "id", "order_id") and _pick(order, "status") else None
        return cls(
            order_id=order_id,
            status=status,
            order=parsed,
            merchant_txn_id=_str(order, "merchant_txn_id") or _str(body, "merchant_txn_id"),
            event=_str(body, "event", "type"),
            event_id=_str(body, "event_id"),
            sent_at=_when(body, "timestamp"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class RateLimit:
    limit: Optional[int]
    remaining: Optional[int]
    reset: Optional[float]


def _each(model: Any, value: Any) -> tuple[Any, ...]:
    return tuple(model.from_api(item) for item in _list(value) if isinstance(item, Mapping))


@dataclass(frozen=True)
class Transaction:
    id: str
    type: Optional[str]
    status: Optional[str]
    amount: Optional[Decimal]
    balance_before: Optional[Decimal]
    balance_after: Optional[Decimal]
    note: Optional[str]
    created_at: Optional[datetime]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Transaction:
        return cls(
            id=_str(body, "id") or "",
            type=_str(body, "type"),
            status=_str(body, "status"),
            amount=_money(body, "amount"),
            balance_before=_money(body, "balanceBefore"),
            balance_after=_money(body, "balanceAfter"),
            note=_str(body, "note"),
            created_at=_when(body, "createdAt"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class TransactionPage:
    items: tuple[Transaction, ...]
    total: Optional[int]
    page: int
    limit: int
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def has_more(self) -> bool:
        return self.total is not None and self.page * self.limit < self.total

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> TransactionPage:
        return cls(
            items=_each(Transaction, body.get("items")),
            total=_int(body, "total"),
            page=_int(body, "page") or 1,
            limit=_int(body, "limit") or 50,
            raw=dict(body),
        )


@dataclass(frozen=True)
class WebhookDelivery:
    id: str
    event: Optional[str]
    event_id: Optional[str]
    attempt: Optional[int]
    status: Optional[str]
    response_status: Optional[int]
    duration_ms: Optional[int]
    created_at: Optional[datetime]
    next_retry_at: Optional[datetime]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> WebhookDelivery:
        return cls(
            id=_str(body, "id") or "",
            event=_str(body, "event"),
            event_id=_str(body, "event_id"),
            attempt=_int(body, "attempt"),
            status=_str(body, "status"),
            response_status=_int(body, "response_status"),
            duration_ms=_int(body, "duration_ms"),
            created_at=_when(body, "created_at"),
            next_retry_at=_when(body, "next_retry_at"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class WebhookTest:
    ok: bool
    status: Optional[int]
    error: Optional[str]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> WebhookTest:
        return cls(
            ok=bool(_bool(body, "ok")),
            status=_int(body, "status"),
            error=_str(body, "error"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class SubscriptionState:
    plan: Optional[str]
    expires_at: Optional[datetime]
    auto_renew: bool
    active: bool
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> SubscriptionState:
        return cls(
            plan=_str(body, "plan"),
            expires_at=_when(body, "planExpiresAt"),
            auto_renew=bool(_bool(body, "planAutoRenew")),
            active=bool(_bool(body, "subscriptionActive")),
            raw=dict(body),
        )


@dataclass(frozen=True)
class PlanPrice:
    plan: str
    price: Optional[Decimal]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> PlanPrice:
        return cls(
            plan=_str(body, "plan") or "",
            price=_money(body, "priceUsd"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class ActivationQuote:
    plan: str
    list_price: Optional[Decimal]
    charged: Optional[Decimal]
    first_purchase: bool
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> ActivationQuote:
        return cls(
            plan=_str(body, "plan") or "",
            list_price=_money(body, "listPriceUsd"),
            charged=_money(body, "chargedAmountUsd"),
            first_purchase=bool(_bool(body, "firstPurchase")),
            raw=dict(body),
        )


@dataclass(frozen=True)
class PaymentMethod:
    code: str
    label: Optional[str]
    min_amount: Optional[Decimal]
    max_amount: Optional[Decimal]
    network: Optional[str]
    memo_required: bool
    expires_in_minutes: Optional[int]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> PaymentMethod:
        return cls(
            code=_str(body, "code") or "",
            label=_str(body, "label"),
            min_amount=_money(body, "minAmountUsd"),
            max_amount=_money(body, "maxAmountUsd"),
            network=_str(body, "network"),
            memo_required=bool(_bool(body, "memoRequired")),
            expires_in_minutes=_int(body, "expiresInMinutes"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class Payment:
    id: str
    status: Optional[str]
    amount: Optional[Decimal]
    unique_amount: Optional[Decimal]
    network: Optional[str]
    payment_url: Optional[str]
    address: Optional[str]
    memo: Optional[str]
    binance_id: Optional[str]
    verify_attempts: Optional[int]
    expires_at: Optional[datetime]
    completed_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    created_at: Optional[datetime]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def payable(self) -> Optional[Decimal]:
        return self.unique_amount if self.unique_amount is not None else self.amount

    @property
    def paid(self) -> bool:
        return self.status == "completed"

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Payment:
        body = _map(body.get("payment")) or body
        return cls(
            id=_str(body, "id") or "",
            status=_str(body, "status"),
            amount=_money(body, "amount"),
            unique_amount=_money(body, "uniqueAmount"),
            network=_str(body, "network"),
            payment_url=_str(body, "paymentUrl"),
            address=_str(body, "address"),
            memo=_str(body, "memo"),
            binance_id=_str(body, "binanceId"),
            verify_attempts=_int(body, "verifyAttempts"),
            expires_at=_when(body, "expiresAt"),
            completed_at=_when(body, "completedAt"),
            cancelled_at=_when(body, "cancelledAt"),
            created_at=_when(body, "createdAt"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class SteamGame:
    app_id: int
    name: str
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> SteamGame:
        return cls(
            app_id=_int(body, "appid") or 0,
            name=_str(body, "name") or "",
            raw=dict(body),
        )


@dataclass(frozen=True)
class SteamGames:
    games: tuple[SteamGame, ...]
    total: Optional[int]
    truncated: bool
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> SteamGames:
        return cls(
            games=_each(SteamGame, body.get("games")),
            total=_int(_map(body.get("meta")), "total"),
            truncated=bool(_map(body.get("meta")).get("truncated")),
            raw=dict(body),
        )


@dataclass(frozen=True)
class SteamGift:
    sub_id: int
    name: str
    prices: Mapping[str, Decimal]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> SteamGift:
        return cls(
            sub_id=_int(body, "sub_id") or 0,
            name=_str(body, "name") or "",
            prices={
                str(item["region"]): price for item in _list(body.get("regions"))
                if isinstance(item, Mapping) and item.get("region") and (price := _money(item, "price")) is not None
            },
            raw=dict(body),
        )


@dataclass(frozen=True)
class SteamGiftOffers:
    app_id: int
    offers: tuple[SteamGift, ...]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def get(self, sub_id: int) -> Optional[SteamGift]:
        return next((offer for offer in self.offers if offer.sub_id == sub_id), None)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> SteamGiftOffers:
        return cls(
            app_id=_int(body, "appid") or 0,
            offers=_each(SteamGift, body.get("offers")),
            raw=dict(body),
        )


@dataclass(frozen=True)
class Game:
    game_id: str
    name: str
    region: Optional[str]
    platform: Optional[str]
    region_restricted: bool
    app_id: Optional[int]
    image_url: Optional[str]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Game:
        return cls(
            game_id=_str(body, "game_id") or "",
            name=_str(body, "name", "GameName") or "",
            region=_str(body, "region"),
            platform=_str(body, "platform"),
            region_restricted=bool(_bool(body, "region_restriction")),
            app_id=_int(body, "appid"),
            image_url=_str(body, "imageurl"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class GamePage:
    items: tuple[Game, ...]
    total: Optional[int]
    next_cursor: Optional[str]
    has_more: bool
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> GamePage:
        return cls(
            items=_each(Game, body.get("items")),
            total=_int(_map(body.get("meta")), "total"),
            next_cursor=_str(_map(body.get("meta")), "next_cursor"),
            has_more=bool(_map(body.get("meta")).get("has_more")) and bool(_map(body.get("meta")).get("next_cursor")),
            raw=dict(body),
        )


@dataclass(frozen=True)
class GameOffers:
    game: Game
    offers: tuple[Offer, ...]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def get(self, key_id: str) -> Optional[Offer]:
        return next((offer for offer in self.offers if offer.id == key_id), None)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> GameOffers:
        return cls(
            game=Game.from_api(body),
            offers=_each(Offer, body.get("keys")),
            raw=dict(body),
        )


def _countries(value: Any) -> dict[str, str]:
    return {str(item["code"]): str(item.get("name") or "") for item in _list(value)
            if isinstance(item, Mapping) and item.get("code")}


@dataclass(frozen=True)
class RegionRestriction:
    game_id: str
    region_type: Optional[str]
    has_availability: bool
    available: Mapping[str, str]
    unavailable: Mapping[str, str]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> RegionRestriction:
        return cls(
            game_id=_str(body, "game_id") or "",
            region_type=_str(body, "region_type"),
            has_availability=bool(_bool(body, "has_availability")),
            available=_countries(body.get("available")),
            unavailable=_countries(body.get("unavailable")),
            raw=dict(body),
        )


@dataclass(frozen=True)
class ManualService:
    id: str
    name: str
    kind: Optional[str]
    chat: bool
    info: Optional[str]
    image_url: Optional[str]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> ManualService:
        return cls(
            id=_str(body, "id") or "",
            name=_str(body, "name") or "",
            kind=_str(body, "kind"),
            chat=bool(_bool(body, "chat")),
            info=_str(body, "info"),
            image_url=_str(body, "imageurl"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class ManualOffer:
    id: str
    name: str
    price: Optional[Decimal]
    delivery_minutes: Optional[int]
    note: Optional[str]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> ManualOffer:
        return cls(
            id=_str(body, "id") or "",
            name=_str(body, "name") or "",
            price=_money(body, "price_usd"),
            delivery_minutes=_int(body, "delivery_minutes"),
            note=_str(body, "note_product"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class ManualOffers:
    service_id: str
    service: ManualService
    offers: tuple[ManualOffer, ...]
    fields: tuple[InputField, ...]
    info: Optional[str]
    image_url: Optional[str]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def get(self, offer_id: str) -> Optional[ManualOffer]:
        return next((offer for offer in self.offers if offer.id == offer_id), None)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> ManualOffers:
        return cls(
            service_id=_str(body, "manual_service_id") or "",
            service=ManualService.from_api(_map(body.get("category"))),
            offers=_each(ManualOffer, body.get("items")),
            fields=tuple(InputField.from_api({"key": item.get("code"), "label": item.get("name")})
                         for item in _list(body.get("fields")) if isinstance(item, Mapping)),
            info=_str(body, "info"),
            image_url=_str(body, "imageurl"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class ChatMessage:
    sender: Optional[str]
    text: Optional[str]
    images: tuple[str, ...]
    created_at: Optional[datetime]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> ChatMessage:
        body = _map(body.get("message")) or body
        return cls(
            sender=_str(body, "sender"),
            text=_str(body, "body"),
            images=tuple(str(url) for url in _list(body.get("image_urls")) or [body.get("image_url")] if url),
            created_at=_when(body, "created_at"),
            raw=dict(body),
        )


@dataclass(frozen=True)
class Chat:
    opened: bool
    frozen: bool
    read_only: bool
    messages: tuple[ChatMessage, ...]
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> Chat:
        return cls(
            opened=bool(_bool(body, "chat_opened")),
            frozen=bool(_bool(body, "chat_frozen")),
            read_only=bool(_bool(body, "chat_read_only")),
            messages=_each(ChatMessage, body.get("messages")),
            raw=dict(body),
        )


@dataclass(frozen=True)
class FunPayLogin:
    api_key: Optional[str] = field(repr=False)
    device_token: Optional[str] = field(repr=False)
    challenge_id: Optional[str] = field(repr=False)
    method: Optional[str]
    email_masked: Optional[str]
    code_expires_in: Optional[int]
    user: Mapping[str, Any] = field(default_factory=dict, repr=False)
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def needs_code(self) -> bool:
        return self.api_key is None and self.challenge_id is not None

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> FunPayLogin:
        return cls(
            api_key=_str(body, "apiKey"),
            device_token=_str(body, "deviceToken"),
            challenge_id=_str(body, "challengeId"),
            method=_str(body, "method"),
            email_masked=_str(body, "emailMasked"),
            code_expires_in=_int(body, "codeExpiresInSec"),
            user=dict(_map(body.get("user"))),
            raw=dict(body),
        )


@dataclass(frozen=True)
class FunPayAccount:
    login: Optional[str]
    email: Optional[str]
    balance: Optional[Decimal]
    subscription: SubscriptionState
    addon_active: bool
    addon_status: Optional[str]
    addon_price: Optional[Decimal]
    addon_ends_at: Optional[datetime]
    addon_auto_renew: bool
    raw: Mapping[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_api(cls, body: Mapping[str, Any]) -> FunPayAccount:
        user, addon = _map(body.get("user")), _map(body.get("addon"))
        return cls(
            login=_str(user, "login"),
            email=_str(user, "email"),
            balance=_money(user, "balanceUsd"),
            subscription=SubscriptionState.from_api(user),
            addon_active=bool(_bool(addon, "active")),
            addon_status=_str(addon, "status"),
            addon_price=_money(addon, "priceUsd"),
            addon_ends_at=_when(addon, "currentPeriodEnd"),
            addon_auto_renew=bool(_bool(addon, "autoRenew")),
            raw=dict(body),
        )
