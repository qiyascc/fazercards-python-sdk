# Game keys

## Catalog

```python
games = fc.gamekeys.all_games()
offers = fc.gamekeys.offers("7_days_to_die_global")
print(offers.game.platform, offers.offers[0].price, offers.offers[0].stock)
```

`games(limit, cursor)` reads one page of up to 500 and `all_games()` follows the cursor. When `game.region_restricted` is `True`, read the countries before selling:

```python
regions = fc.gamekeys.regions("7_days_to_die_global")
print(regions.region_type, "AZ" in regions.available)
```

`available` and `unavailable` map a country code to its English name.

## Order

```python
order = fc.gamekeys.order("7_days_to_die_global", "7_days_to_die", quantity=1, idempotency_key="ORDER-1045")
print(order.codes)
```

The keys are in `order.codes`, as for gift cards. If FazerCards completes the order before the keys are attached, the client reads it again (`code_checks`), and `order.awaiting_codes` stays `True` while they are missing.
