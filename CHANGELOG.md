# Changelog

## 0.2.0

The client now covers every call in the public FazerCards API document.

New:

- `gamekeys`: catalog, offers, countries and orders, with the same late code check as gift cards
- `steam_gifts`: games, editions with regional prices, orders by friend invite link
- `manual`: manual services, orders and their chat, with images
- `subscription`: state, plans, quote, activation, auto renewal and plan change
- `payments`: balance top-up invoices, direct invoices and their status
- `funpay`: the FunPay panel login steps and account
- `account`: transactions, and webhook delete, test, deliveries and secret rotation
- `topups.validation_game` finds the ID check for a regional category such as `free_fire_cis`
- `APIError.code` and `APIError.retry_after`, `UnprocessableError` for a 422, `Order.recipient`
- `WebhookEvent.event_id`, `sent_at` and `is_test`, and the `WebhookEventType` names
- `request` takes a `query`

Fixed:

- Codes of a game key order were not read
- Game key, Steam gift and manual orders had the kind `unknown`
- `orders.list` leaves codes out, so its delivered gift cards were wrongly reported as `awaiting_codes`; see `Order.listed`
- `set_webhook` returned an empty webhook; it now reads the saved one back, with its secret
- Telegram usernames may be given as a `t.me` link
- Steam amounts in RUB, UAH and KZT take up to four decimals, as the API allows

Changed:

- A `Retry-After` longer than `backoff_cap` raises at once with `retry_after` set, instead of retrying too early

## 0.1.2

- Project and author links point to qiyas.cc, the new address of the site. No code changes.

## 0.1.1

- `orders.get` leaves the id format to the API and only refuses an empty id or one that would change the path
- Steam amounts always go out with two decimals

## 0.1.0

- Sync `FazerCards` and async `AsyncFazerCards`
- Top-ups, gift cards, Telegram Stars and Premium, Steam wallet, orders, balance, account and webhook settings
- Cursor paged categories and numbered order pages, with helpers that read every page
- Top-up, gift card and Steam orders always carry an Idempotency-Key, with an optional shop prefix
- Orders are never resent after an ambiguous failure; `OutcomeUnknownError` carries the key
- A reused key that returns another item raises `KeyCollisionError`
- Gift card orders that come back completed without codes are read again
- Reads retry with backoff, 429 waits for `Retry-After`, connection failures retry because nothing was sent
- Webhook signature check in constant time, with a body size limit
- goodconf settings, endpoint paths and messages are configurable
