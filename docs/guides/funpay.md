# FunPay panel

These calls need an active subscription and the FunPay addon.

```python
login = fc.funpay.login("me@example.com", "password")
if login.needs_code:
    login = fc.funpay.verify_code(login.challenge_id, "123456")

with FazerCards(login.api_key) as panel:
    print(panel.funpay.me().addon_ends_at)
```

`send_email_code(challenge_id)` sends the e-mail code again. The API key, device token and challenge id are left out of `repr()`, but they are still in the object and in `.raw`; do not log those.
