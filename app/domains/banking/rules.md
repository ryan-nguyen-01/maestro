# R-040: Domain rules - banking and finance

## Applies to

Every agent, for requirements, data models, APIs, code, tests, and copy that touch accounts, money, customers, or staff actions.

## Rules

```text
MONEY
R-040-01: An amount is an integer in the currency's smallest unit (VND has no decimals), always stored with its currency.
          Never a float. Rounding happens in one named place with a stated rule.
R-040-02: The ledger is double-entry and append-only. Each transaction balances to zero. A mistake is corrected with a
          reversing entry; nothing updates or deletes a posted entry.
R-040-03: A balance is derived from the ledger, or reconciled with it by a job that reports every difference.

MOVING MONEY
R-040-04: Each request that moves money carries an idempotency key. The same key gives the same result and one movement.
R-040-05: Check and debit happen in one database transaction with a lock or a version check. Two requests at the same time
          never spend the same balance.
R-040-06: A transfer has explicit states: created, authorized, posted, settled, failed, reversed. A timeout of a partner is
          "unknown", not "failed": ask for the status before any retry or refund.
R-040-07: Limits (per transaction, day, customer, channel) are data with an effective date, and are checked on the server.

CONTROL
R-040-08: Maker and checker: who enters a sensitive change (limit, fee, beneficiary, manual posting) cannot approve it.
R-040-09: Every staff and system action on an account leaves an audit record: who, what, before, after, when, from where,
          and the request id. Audit records are append-only.
R-040-10: The server checks the permission on the account itself for each request, not only the login.

DATA
R-040-11: Card verification codes are never stored. Full card and identity numbers stay out of logs, URLs, test data,
          screenshots, and prompts. Screens mask them.
R-040-12: Tests use invented customers and invented account numbers, never a copy of production data.

CONFIRM WITH THE COMPLIANCE OWNER (do not decide or cite a regulation from memory; record the answer and its source)
R-040-13: customer identification, strong authentication by amount, transaction monitoring and reporting, how long to keep
          records, where data may be stored, what a customer must be told about fees.
```

## Tests that always belong to the work

```text
- the same transfer sent twice, also at the same moment: one movement
- two debits at the same moment on a balance that covers one
- a partner timeout after the partner has executed
- the sum of all entries is zero after each scenario
- the maker tries to approve their own change
- a customer asks for another customer's account
```

## Words

| Vietnamese | In code | Meaning |
| --- | --- | --- |
| bút toán | entry | one side of a transaction in the ledger |
| số dư khả dụng | available_balance | balance minus holds |
| phong toả | hold | an amount reserved, not yet debited |
| hạch toán | post | write the balanced entries |
| đối soát | reconciliation | compare with a partner's records |
| đảo giao dịch | reversal | a new transaction that cancels another |

## Violation handling

Work that breaks R-040-01 to R-040-12 is not done. Name the rule in the review. An exception needs the user's decision in
an ADR.
