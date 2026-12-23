# Steam gifts

A Steam gift sends a game to the customer's Steam account through a friend invite link.

```python
games = fc.steam_gifts.games()
offers = fc.steam_gifts.offers(730)
print(offers.get(54029).name, offers.get(54029).prices)
```

FazerCards allows the full game list once every 3 minutes per API key, so keep the answer. `prices` maps a region to a USD `Decimal`. The price is calculated again when you order.

```python
order = fc.steam_gifts.order("https://s.team/p/abcd-efgh/TOKEN", app_id=730, sub_id=54029, region="CIS",
                             idempotency_key="ORDER-1047")
```

The invite must be an `s.team/p/` link; anything else raises `InvalidRequestError` before sending. The balance is charged at once and the gift is sent in the background, so follow the order by webhook or with `fc.orders.wait(order.id)`.
