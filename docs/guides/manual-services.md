# Manual services

Manual services are fulfilled by a person at FazerCards.

```python
for service in fc.manual.services():
    print(service.id, service.name, service.info)

offers = fc.manual.offers("service_id")
print(offers.fields, offers.offers[0].price, offers.offers[0].delivery_minutes)

order = fc.manual.order("service_id", "offer_id", {"email": "buyer@example.com"}, idempotency_key="ORDER-1046")
print(order.deadline_at, order.chat_required)
```

Pass `fields` only when `offers.fields` lists some; use their `key`.

## Chat

```python
chat = fc.manual.chat(order.id)
for message in chat.messages:
    print(message.sender, message.text, message.images)

fc.manual.send_message(order.id, "Here is the screenshot", image=("screen.png", open("screen.png", "rb").read()))
```

A message needs text, an image or both. It is sent once: a timeout raises `OutcomeUnknownError`, so read the chat before sending it again.
