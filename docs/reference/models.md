# Models and enums

Everything the SDK returns is a frozen dataclass. Money is `Decimal`, times are timezone aware `datetime` objects, and models built from FazerCards answers keep the original in `.raw`, left out of `repr()` and equality.

| Model | Returned by | Guide |
| --- | --- | --- |
| `Balance` | `balance`, `account.balance` | [Account](../guides/account.md) |
| `Account` | `account.me` | [Account](../guides/account.md#account-details) |
| `Webhook` | `account.webhook`, `set_webhook` | [Webhooks](../guides/webhooks.md) |
| `CategoryPage`, `Category` | `categories`, `all_categories` | [Catalog](../guides/catalog.md) |
| `Offers`, `Offer`, `InputField` | `offers`, `cards` | [Catalog](../guides/catalog.md#offers) |
| `ValidationGame` | `topups.validation_games` | [Top-ups](../guides/topups.md) |
| `PlayerCheck` | `topups.validate` | [Top-ups](../guides/topups.md) |
| `Order`, `StatusChange` | every order call, `orders.get`, `wait` | [Orders](../guides/orders.md) |
| `OrderPage` | `orders.list` | [Orders](../guides/orders.md#list-orders) |
| `StarsQuote`, `PremiumQuote`, `PremiumPlan` | `telegram.*_quote` | [Telegram](../guides/telegram.md) |
| `SteamRates`, `SteamLogin` | `steam.rates`, `steam.check_login` | [Steam](../guides/steam.md) |
| `WebhookEvent` | `verify_webhook`, `parse_webhook` | [Webhooks](../guides/webhooks.md#the-event) |
| `Transaction`, `TransactionPage` | `account.transaction`, `transactions` | [Account](../guides/account.md) |
| `WebhookDelivery`, `WebhookTest` | `account.webhook_deliveries`, `test_webhook` | [Webhooks](../guides/webhooks.md) |
| `SubscriptionState`, `PlanPrice`, `ActivationQuote`, `Payment`, `PaymentMethod` | `subscription`, `payments` | [Balance and subscription](../guides/billing.md) |
| `Game`, `GamePage`, `GameOffers`, `RegionRestriction` | `gamekeys` | [Game keys](../guides/gamekeys.md) |
| `SteamGame`, `SteamGames`, `SteamGift`, `SteamGiftOffers` | `steam_gifts` | [Steam gifts](../guides/steam-gifts.md) |
| `ManualService`, `ManualOffers`, `ManualOffer`, `Chat`, `ChatMessage` | `manual` | [Manual services](../guides/manual-services.md) |
| `FunPayLogin`, `FunPayAccount` | `funpay` | [FunPay panel](../guides/funpay.md) |
| `RateLimit` | `fc.rate_limit` | [Account](../guides/account.md#rate-limits) |

```{eval-rst}
.. autoclass:: fazercards_sdk.Balance
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Account
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Webhook
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.CategoryPage
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Category
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Offers
   :members: get
   :undoc-members: false
.. autoclass:: fazercards_sdk.Offer
   :members: in_stock
   :undoc-members: false
.. autoclass:: fazercards_sdk.InputField
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.ValidationGame
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.PlayerCheck
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Order
   :members: delivered, failed, in_flight, awaiting_codes, with_key
   :undoc-members: false
.. autoclass:: fazercards_sdk.StatusChange
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.OrderPage
   :members: has_more
   :undoc-members: false
.. autoclass:: fazercards_sdk.StarsQuote
   :members: price
   :undoc-members: false
.. autoclass:: fazercards_sdk.PremiumQuote
   :members: plan
   :undoc-members: false
.. autoclass:: fazercards_sdk.PremiumPlan
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.SteamRates
   :members: convert
   :undoc-members: false
.. autoclass:: fazercards_sdk.SteamLogin
   :members: valid
   :undoc-members: false
.. autoclass:: fazercards_sdk.WebhookEvent
   :members: needs_lookup
   :undoc-members: false
.. autoclass:: fazercards_sdk.RateLimit
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Transaction
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.TransactionPage
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.WebhookDelivery
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.WebhookTest
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.SubscriptionState
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.PlanPrice
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.ActivationQuote
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.PaymentMethod
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Payment
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.SteamGame
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.SteamGames
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.SteamGift
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.SteamGiftOffers
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Game
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.GamePage
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.GameOffers
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.RegionRestriction
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.ManualService
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.ManualOffer
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.ManualOffers
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.ChatMessage
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.Chat
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.FunPayLogin
   :members:
   :undoc-members: false
.. autoclass:: fazercards_sdk.FunPayAccount
   :members:
   :undoc-members: false
```

## Enums and constants

| Name | Values |
| --- | --- |
| `OrderStatus` | `created`, `pending`, `processing`, `completed`, `delivered`, `success`, `failed`, `refund`, `refunded`, `cancelled`, `canceled`, `error`, `unknown`. Properties `delivered`, `failed`, `in_flight`, `final` |
| `OrderKind` | `topup`, `gift_card`, `telegram_stars`, `telegram_premium`, `steam_topup`, `game_key`, `steam_gift`, `manual_transfer`, `manual_replenishment`, `unknown` |
| `SteamCurrency` | `USD`, `RUB`, `UAH`, `KZT` |
| `Plan` | `bronze`, `silver`, `gold` |
| `WebhookEventType` | `order.created`, `order.status_changed`, `manual_service.chat.message`, `manual_service.chat.waiting_reply`, `webhook.test` |
| `PREMIUM_MONTHS` | `(3, 6, 12)` |
| `SIGNATURE_HEADER` | `"X-Webhook-Signature"` |

```{eval-rst}
.. autoclass:: fazercards_sdk.OrderStatus
   :members: delivered, failed, in_flight, final, of
   :undoc-members:
   :member-order: bysource
.. autoclass:: fazercards_sdk.OrderKind
   :members: of
   :undoc-members:
   :member-order: bysource
.. autoclass:: fazercards_sdk.SteamCurrency
   :members:
   :undoc-members:
   :member-order: bysource
```
