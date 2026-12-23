from __future__ import annotations

from decimal import Decimal

import httpx
import pytest

from fazercards_sdk import (
    BadRequestError,
    Endpoints,
    InvalidRequestError,
    KeyCollisionError,
    OrderKind,
    OutcomeUnknownError,
    ServerError,
    UnprocessableError,
    WebhookEventType,
    parse_webhook,
)

STATE = {"ok": True, "plan": "gold", "planExpiresAt": "2027-01-17T18:17:11.269Z", "planAutoRenew": True,
         "subscriptionActive": True, "currency": "USD"}
PAYMENT = {"ok": True, "payment": {"id": "tx12", "network": "usdt", "amount": "20.0000", "uniqueAmount": None,
                                   "status": "processing", "paymentUrl": "https://pay.example/tx12"}}


def key_order(keys=("AAAA-BBBB",), key_id="7_days_to_die"):
    return {"ok": True, "order": {"id": "ord-5", "kind": "game_key", "status": "completed", "key_id": key_id,
                                  "category_id": "seven", "price_usd_per_key": "15.5287", "total_usd": "15.5287",
                                  "keys": list(keys)}}


def test_every_documented_path_has_an_endpoint():
    documented = {
        "/me", "/balance", "/transactions", "/transactions/{}", "/account/webhook",
        "/account/webhook/secret/regenerate", "/account/webhook/test", "/account/webhook/deliveries", "/orders",
        "/orders/{}", "/subscription", "/subscription/plans", "/subscription/activation-quote",
        "/subscription/activate-from-balance", "/subscription/auto-renew", "/subscription/plan", "/payments/methods",
        "/payments/create", "/payments/direct/networks", "/payments/direct", "/payments/{}", "/payments/{}/verify",
        "/steam-topup/rates", "/steam-topup/check-login", "/steam-topup/order", "/steam-gifts/games",
        "/steam-gifts/games/{}", "/steam-gifts/order", "/telegram/stars", "/telegram/premium", "/telegram/stars/buy",
        "/telegram/premium/buy", "/gamekeys", "/gamekeys/keys", "/gamekeys/region-restriction", "/gamekeys/order",
        "/giftcards", "/giftcards/cards", "/giftcards/order", "/topups", "/topups/offers", "/topups/order",
        "/topups/validate-id", "/manual-services", "/manual-services/{}/offers", "/manual-services/order",
        "/manual-services/orders/{}/chat", "/funpay/login", "/funpay/login/verify-code",
        "/funpay/login/send-email-code", "/funpay/me",
    }
    ours = {"/".join("{}" if part.startswith("{") else part for part in path.split("/"))
            for path in Endpoints().model_dump().values()}
    assert ours == documented


def test_game_keys_catalog(gw, fc):
    game = {"name": "7 Days to Die", "game_id": "seven", "region": "GLOBAL", "platform": "Steam",
            "region_restriction": True, "appid": 251570, "imageurl": None}
    gw.reply({"ok": True, "items": [game], "meta": {"total": 2, "next_cursor": "n", "has_more": True}})
    gw.reply({"ok": True, "items": [dict(game, game_id="eight")], "meta": {"next_cursor": None, "has_more": False}})
    games = fc.gamekeys.all_games()
    assert [g.game_id for g in games] == ["seven", "eight"] and games[0].app_id == 251570
    assert gw.queries[1]["cursor"] == "n"
    gw.reply({"ok": True, "game_id": "seven", "GameName": "7 Days to Die", "keys": [
        {"key_id": "std", "name": "Standard", "price_usd": "15.5287", "stock": 76, "max_order_quantity": 76}]})
    offers = fc.gamekeys.offers("seven")
    assert offers.game.name == "7 Days to Die" and offers.get("std").price == Decimal("15.5287")
    gw.reply({"ok": True, "game_id": "seven", "region_type": "CIS", "has_availability": True,
              "available": [{"code": "AZ", "name": "Azerbaijan"}], "unavailable": []})
    assert fc.gamekeys.regions("seven").available == {"AZ": "Azerbaijan"}


def test_game_key_order_returns_its_keys_even_when_late(gw, fc):
    gw.reply(key_order(keys=())).reply(key_order())
    order = fc.gamekeys.order("seven", "7_days_to_die", idempotency_key="K-1")
    assert order.codes == ("AAAA-BBBB",) and order.kind is OrderKind.GAME_KEY
    assert order.unit_price == Decimal("15.5287") and order.offer_id == "7_days_to_die"
    assert gw.header("idempotency-key", 0) == "K-1" and gw.paths[1] == "/api/v2/orders/ord-5"


def test_reused_key_on_another_game_key_is_a_collision(gw, fc):
    gw.reply(key_order(key_id="deluxe"))
    with pytest.raises(KeyCollisionError):
        fc.gamekeys.order("seven", "7_days_to_die", idempotency_key="K-1")


def test_steam_gifts(gw, fc):
    gw.reply({"ok": True, "games": [{"name": "Counter-Strike 2", "appid": 730}],
              "meta": {"total": 9, "truncated": True}})
    games = fc.steam_gifts.games(limit=1)
    assert games.games[0].app_id == 730 and games.truncated and games.total == 9
    gw.reply({"ok": True, "appid": 730, "offers": [
        {"sub_id": 54029, "name": "Prime", "regions": [{"region": "CIS", "price": "14.7430"}]}]})
    assert fc.steam_gifts.offers(730).get(54029).prices == {"CIS": Decimal("14.7430")}
    gw.reply({"ok": True, "order": {"id": "ord-6", "kind": "steam_gift", "status": "created"}}, status=201)
    order = fc.steam_gifts.order("https://s.team/p/abcd-efgh/XYZ", 730, 54029, "CIS", idempotency_key="G-1")
    assert order.kind is OrderKind.STEAM_GIFT and order.idempotency_key == "G-1"
    assert gw.body() == {"invite_url": "https://s.team/p/abcd-efgh/XYZ", "app_id": 730, "sub_id": 54029,
                         "region": "CIS"}
    with pytest.raises(InvalidRequestError):
        fc.steam_gifts.order("https://evil.example/p/abcd", 730, 54029, "CIS")


def test_manual_service_order_and_chat(gw, fc):
    gw.reply({"ok": True, "manual_service_id": "svc", "category": {"id": "svc", "name": "Svc", "chat": True},
              "items": [{"id": "9", "name": "Account", "price_usd": "126.6380", "delivery_minutes": 1440}],
              "fields": [{"code": "email", "name": "E-mail"}], "info": ""})
    offers = fc.manual.offers("svc")
    assert offers.get("9").delivery_minutes == 1440 and offers.fields[0].key == "email" and offers.service.chat
    gw.reply({"ok": True, "order_id": "ord-7", "kind": "manual_transfer", "status": "created", "category_id": "svc",
              "product_id": "9", "product_name": "Account", "price_usd": "126.6380",
              "deadline_at": "2026-12-24T10:00:00Z", "chat_required": True, "chat_status": "not_opened"})
    order = fc.manual.order("svc", "9", {"email": "a@b.example"}, idempotency_key="M-1")
    assert order.id == "ord-7" and order.kind is OrderKind.MANUAL_TRANSFER and order.chat_required
    assert order.offer_name == "Account" and order.deadline_at is not None
    gw.reply({"ok": True, "message": {"sender": "user", "body": "hi", "image_urls": ["https://cdn/x.png"]}})
    sent = fc.manual.send_message("ord-7", "hi", image=b"PNG")
    assert sent.text == "hi" and sent.images == ("https://cdn/x.png",)
    request = gw.requests[-1]
    assert request.headers["content-type"].startswith("multipart/form-data")
    assert b'name="body"' in request.content and b'name="image"' in request.content
    gw.reply({"ok": True, "chat_opened": True, "messages": [{"sender": "admin", "body": "hello"}]})
    assert fc.manual.chat("ord-7").messages[0].sender == "admin"
    with pytest.raises(InvalidRequestError):
        fc.manual.send_message("ord-7", " ")


def test_text_only_chat_message_is_still_multipart(gw, fc):
    fc.manual.send_message("ord-7", "hi")
    assert gw.requests[0].headers["content-type"].startswith("multipart/form-data")
    assert b"filename" not in gw.requests[0].content


def test_subscription(gw, fc):
    gw.reply(STATE)
    state = fc.subscription.get()
    assert state.plan == "gold" and state.active and state.auto_renew and state.expires_at.year == 2027
    gw.reply({"ok": True, "plans": [{"plan": "bronze", "priceUsd": "3.9900"}]})
    assert fc.subscription.plans()[0].price == Decimal("3.99")
    gw.reply({"ok": True, "plan": "gold", "listPriceUsd": "20", "chargedAmountUsd": "10", "firstPurchase": True})
    assert fc.subscription.quote("GOLD", "PROMO").charged == Decimal("10")
    assert gw.queries[-1] == {"plan": "gold", "promo_code": "PROMO"}
    gw.reply(STATE)
    fc.subscription.set_auto_renew(False)
    assert gw.requests[-1].method == "PATCH" and gw.body() == {"planAutoRenew": False}
    with pytest.raises(InvalidRequestError):
        fc.subscription.change_plan("platinum")


@pytest.mark.parametrize("call", [
    lambda fc: fc.subscription.activate("gold"),
    lambda fc: fc.subscription.change_plan("gold"),
    lambda fc: fc.payments.create(20),
    lambda fc: fc.payments.create_direct(20, "trc20"),
    lambda fc: fc.payments.verify("tx12", "1"),
    lambda fc: fc.account.regenerate_webhook_secret(),
    lambda fc: fc.manual.send_message("ord-7", "hi"),
])
def test_calls_that_cost_something_are_never_repeated(gw, fc, call):
    gw.fail(httpx.ReadTimeout("slow"))
    with pytest.raises(OutcomeUnknownError):
        call(fc)
    assert len(gw.requests) == 1


def test_payments(gw, fc):
    gw.reply(PAYMENT, status=201)
    payment = fc.payments.create("20.50")
    assert gw.body() == {"method": "usdt", "amount": 20.5}
    assert payment.payment_url == "https://pay.example/tx12" and payment.payable == Decimal("20") and not payment.paid
    gw.reply({"ok": True, "payment": dict(PAYMENT["payment"], uniqueAmount="20.03", status="completed")})
    payment = fc.payments.get("tx12")
    assert payment.payable == Decimal("20.03") and payment.paid


def test_api_error_code_is_readable(gw, fc):
    gw.reply({"ok": False, "error": "Retired", "code": "method_retired"}, status=400)
    with pytest.raises(BadRequestError) as info:
        fc.payments.create(20, "trc20")
    assert info.value.code == "method_retired"


def test_transactions(gw, fc):
    row = {"id": "tx1", "type": "debit", "status": "completed", "amount": "41.6160", "balanceBefore": "100",
           "balanceAfter": "58.3840", "note": None, "createdAt": "2026-12-23T19:28:55.242Z"}
    gw.reply({"ok": True, "items": [row], "total": 3, "page": 1, "limit": 1})
    page = fc.account.transactions(limit=1)
    assert page.has_more and page.items[0].balance_after == Decimal("58.3840")
    gw.reply({"ok": True, "transaction": row})
    assert fc.account.transaction("tx1").amount == Decimal("41.6160")


def test_webhook_management(gw, fc):
    hook = {"url": "https://shop.example/hook", "secret": "s3cret", "enabled": True}
    gw.reply({"ok": True}).reply({"ok": True, "webhook": hook})
    saved = fc.account.set_webhook("https://shop.example/hook", enabled=True)
    assert saved.url == hook["url"] and saved.secret == "s3cret" and "s3cret" not in repr(saved)
    assert [r.method for r in gw.requests] == ["PUT", "GET"]
    gw.reply({"ok": True, "secret": "new"})
    assert fc.account.regenerate_webhook_secret() == "new"
    gw.reply({"ok": False, "status": 500, "error": "HTTP 500"})
    assert not fc.account.test_webhook().ok
    gw.reply({"ok": True, "deliveries": [{"id": "1", "event": "webhook.test", "attempt": 1, "status": "failed"}]})
    assert fc.account.webhook_deliveries()[0].status == "failed"
    gw.reply({"ok": True})
    assert fc.account.delete_webhook() is None and gw.requests[-1].method == "DELETE"


def test_webhook_event_id_and_type():
    event = parse_webhook('{"event": "webhook.test", "event_id": "e-1", '
                          '"timestamp": "2026-12-23T10:00:00Z", "data": {}}')
    assert event.is_test and event.event_id == "e-1" and event.sent_at is not None and not event.needs_lookup
    assert event.event == WebhookEventType.TEST


def test_validation_game_for_a_regional_category(gw, fc):
    games = {"ok": True, "items": [{"category_id": c, "name": c} for c in ("free", "free_fire", "pubg_mobile")]}
    gw.reply(games).reply(games)
    assert fc.topups.validation_game("free_fire_cis").category_id == "free_fire"
    assert fc.topups.validation_game("pubg_mobilex") is None


def test_unconfirmed_player_is_unprocessable(gw, fc):
    gw.reply({"ok": False, "error": "Not confirmed"}, status=422)
    with pytest.raises(UnprocessableError):
        fc.topups.validate("pubg_mobile", "1")


def test_a_long_retry_after_is_reported_instead_of_ignored(gw, fc):
    gw.reply({"ok": False, "error": "down"}, status=503, headers={"Retry-After": "60"})
    with pytest.raises(ServerError) as info:
        fc.topups.validate("pubg_mobile", "1")
    assert info.value.retry_after == 60 and len(gw.requests) == 1


@pytest.mark.parametrize("given", ["https://t.me/some_user", "t.me/some_user/", "@some_user", "telegram.me/some_user"])
def test_telegram_links_are_read_as_usernames(gw, fc, given):
    fc.telegram.buy_stars(given, 50)
    assert gw.body()["telegram_username"] == "some_user"


def test_steam_local_currency_takes_four_decimals(gw, fc):
    fc.steam.order("login", "100.1234", "RUB")
    assert gw.body()["amount"] == "100.1234"
    with pytest.raises(InvalidRequestError):
        fc.steam.order("login", "1.234", "USD")


def test_funpay_login_hides_its_secrets(gw, fc):
    gw.reply({"ok": True, "step": "code", "challengeId": "c-1", "method": "email", "emailMasked": "a***"})
    first = fc.funpay.login("a@b.example", " pass word ")
    assert first.needs_code and gw.body()["password"] == " pass word "
    gw.reply({"ok": True, "apiKey": "fc_hidden", "user": {"login": "shop"}})
    done = fc.funpay.verify_code("c-1", "123456")
    assert done.api_key == "fc_hidden" and "fc_hidden" not in repr(done) and not done.needs_code
    gw.reply({"ok": True, "user": {"login": "shop", "balanceUsd": "2.5"}, "addon": {"active": True, "priceUsd": "9"}})
    assert fc.funpay.me().addon_active


async def test_async_client_has_the_new_calls(gw, afc):
    gw.reply(key_order(keys=())).reply(key_order())
    assert (await afc.gamekeys.order("seven", "7_days_to_die")).codes == ("AAAA-BBBB",)
    gw.reply(STATE)
    assert (await afc.subscription.get()).active
    gw.reply({"ok": True}).reply({"ok": True, "webhook": {"url": "https://shop.example/h", "enabled": True}})
    assert (await afc.account.set_webhook("https://shop.example/h")).enabled


def test_listed_gift_cards_are_not_reported_as_waiting_for_codes(gw, fc):
    row = {"id": "ord-1", "kind": "gift_card", "status": "completed", "card_id": "10_usd"}
    gw.reply({"ok": True, "items": [row], "total": 1, "page": 1, "limit": 20})
    order = fc.orders.list().items[0]
    assert order.listed and not order.awaiting_codes
