# Balance and subscription

## Top up the balance

```python
print(fc.payments.methods())
payment = fc.payments.create("50")
print(payment.id, payment.payment_url)
```

Open `payment_url` for the payer; the network is chosen there. Follow the invoice with `fc.payments.get(payment.id)` and check `payment.paid`.

If FazerCards has approved your account for direct invoices, the address comes in the answer:

```python
print(fc.payments.direct_networks())
payment = fc.payments.create_direct("50", "trc20")
print(payment.address, payment.payable, payment.memo)
```

The payer must send exactly `payable`, and include `memo` when there is one. Without approval the call raises `AuthenticationError` with `code` set to `api_payment_access_required`.

## Subscription

```python
state = fc.subscription.get()
print(state.plan, state.expires_at, state.active)

fc.subscription.plans()
fc.subscription.quote("gold").charged
fc.subscription.activate("gold")
fc.subscription.change_plan("silver")
fc.subscription.set_auto_renew(True)
```

`activate` charges the balance, and so does `change_plan` when it is an upgrade on an active subscription.

:::{important}
Invoices, activation and plan changes take no idempotency key. The client sends them once and raises `OutcomeUnknownError` when the answer is lost. Read `subscription.get()` or `account.transactions()` before trying again.
:::
