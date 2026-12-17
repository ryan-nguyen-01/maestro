# R-040: Domain rules - booking, tickets, appointments

## Applies to

Every agent, for requirements, data models, APIs, code, tests, and copy that touch capacity, seats, slots, bookings, or tickets.

## Rules

```text
CAPACITY
R-040-01: One place, one booking: a database constraint guarantees it, not only a check in the code.
R-040-02: Availability is an answer for a moment. The hold decides, and a lost race gets a clear message with alternatives.
R-040-03: A hold has an end time that the server sets and the screen shows. It is released by itself, also when a job is late:
          every read treats an expired hold as free.
R-040-04: Overbooking happens only as a named number that the user decided.

TIME
R-040-05: A start is stored as an instant plus the time zone of the place. Screens show the time of the place and say so.
R-040-06: Duration, preparation time, opening hours, and holidays are data, not code.

BOOKING
R-040-07: A booking has explicit states: held, confirmed, changed, cancelled, attended, no_show. Each change is recorded.
R-040-08: Confirm and pay are idempotent. A payment that arrives after the hold has expired ends in a booking or a refund,
          never in silence.
R-040-09: The cancellation rule that the customer saw is stored with the booking and applies to it.
R-040-10: A ticket code cannot be guessed and is valid once. The check at the door also works with a bad connection.

OPENING OF A SALE
R-040-11: The opening time comes from the server. Limits per customer are checked on the server.
R-040-12: Under load a waiting line with an honest position is better than errors. The order is fair and cannot be skipped.
```

## Tests that always belong to the work

```text
- many buyers and one seat, at the same moment
- a hold that expires during the payment
- the same confirmation twice
- a slot across midnight, and across a change of daylight saving time where the place has one
- cancel one minute before and one minute after the limit
- a ticket scanned twice
```

## Words

| Vietnamese | In code | Meaning |
| --- | --- | --- |
| giữ chỗ | hold | a place reserved until an end time |
| suất | slot, session | one bookable time |
| hạng vé | ticket_class | a price group with its own capacity |
| danh sách chờ | waitlist | customers who get the next free place |
| không đến | no_show | booked, not attended |

## Violation handling

Work that breaks these rules is not done. Name the rule in the review. An exception needs the user's decision in an ADR.
