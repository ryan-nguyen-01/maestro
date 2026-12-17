# R-040: Domain rules - online shop

## Applies to

Every agent, for requirements, data models, APIs, code, tests, and copy that touch products, prices, stock, orders, or payments.

## Rules

```text
PRICE
R-040-01: An amount is an integer in the currency's smallest unit, stored with its currency. Never a float.
R-040-02: The server calculates the total. What the browser sends is a wish, never a price.
R-040-03: An order keeps its own copy of name, price, tax, discount, and shipping fee. A later price change never alters it.
R-040-04: Each promotion states its period with time zone, its limits, who may use it, and what it combines with. The order of
          discounts is written down, and a total never goes below zero.

STOCK
R-040-05: Stock is reserved in one atomic step. Two buyers of the last item: one gets it, the other a clear message.
R-040-06: A reservation expires, and then the stock comes back by itself.

ORDER AND PAYMENT
R-040-07: An order has explicit states: placed, paid, packed, shipped, delivered, cancelled, returned, refunded. Only listed
          transitions are possible, and each one is recorded with who and when.
R-040-08: "Paid" comes from the payment provider's signed callback or status query, never from the return page. The same
          callback twice changes nothing the second time.
R-040-09: The payment page of the provider takes card data. It never passes through this system.
R-040-10: A refund names its order lines and never exceeds what was paid. Stock returns only when the goods do.

CUSTOMER
R-040-11: The full cost, with shipping and fees, is visible before the last step. Guests can buy unless the user decides
          otherwise.
R-040-12: The server checks for each request that the order belongs to the person who asks.
```

## Tests that always belong to the work

```text
- two buyers and one item, at the same moment
- the payment callback twice, late, and before the buyer returns
- a price change between cart and order
- two promotions together, and a discount larger than the total
- a partial return and its refund
- cash on delivery that the buyer refuses, where it is offered
```

## Words

| Vietnamese | In code | Meaning |
| --- | --- | --- |
| mã hàng | sku | one sellable variant |
| tồn khả dụng | available_stock | on hand minus reserved |
| giữ hàng | reservation | stock held for an unpaid order |
| thu hộ (COD) | cash_on_delivery | the carrier collects the money |
| vận đơn | shipment | one parcel with its tracking number |

## Violation handling

Work that breaks these rules is not done. Name the rule in the review. An exception needs the user's decision in an ADR.
