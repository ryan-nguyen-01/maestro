---
name: fast-api-automation
description: Build a tool that works a website or service through its API as fast as possible - buying tickets or limited items at opening time, booking, checking in, watching stock, syncing data. Covers finding the API, warm connections, clock sync with the server, parallel reads, safe retries, and latency measurement. Use when speed or an exact start time matters.
category: backend
---

# Fast API Automation

Everything goes through HTTP calls. A browser appears only where the site wants a person: login with a second factor, a
captcha, a waiting room, a bank's confirmation.

## 1. Find the API

1. The official API, its documentation, or a partner program. Take it when it can do the job.
2. Otherwise the calls that the site makes for the user's own session: let the user export a HAR file from DevTools, and read
   the order of calls, the fields, and the tokens. A HAR holds cookies: keep it out of Git and delete it afterwards.
3. Read the terms and `robots.txt` for automation, and note limits per account and per order. Say in one line what you found.

## 2. Split the work: before, at, and after the start

Speed comes from what no longer has to happen at the start.

| When | Do |
| --- | --- |
| Hours before | log in, store the session in an ignored file, validate it; read ids of event, date, category, delivery; save the buyer's data; rank the choices ("A, else B, else C; at most 2; at most 3,000,000 VND") |
| 5 minutes before | refresh the session, measure the clock offset, open the connections |
| At the start | only the calls that need the open sale: availability, hold, order |
| After the hold | the hold has a time limit: notify the user at once and open the payment page, or pay when the user ordered exactly that, within their limit |

## 3. Make it fast, in order of effect

1. **Fewer calls in a row.** Draw the chain, remove each call whose answer is known before, and run independent reads together.
2. **Warm connections.** One client for the whole run, HTTP/2 when offered, opened before the start. DNS, TCP, and TLS cost two
   to four round trips.
3. **The server's clock.** [timed_api.py](timed_api.py) estimates the offset from the `Date` header. Send so that the request
   arrives just after the opening, not before it.
4. **Close to the server.** Measure the round trip from the places where the user can run it. A near machine beats any change
   of language.
5. **Small work per call.** Build the payloads before the start, parse only the needed fields, log after the run.
6. **Decide without asking.** The ranking from step 2 picks the next choice when the first is gone.

Python with `httpx` is enough: the network takes most of the time. Change the language only when a measurement says so.

## 4. Fail well

- Reads: a short timeout, then again. `Retry-After` is obeyed; without it wait 0.2 s, 0.4 s, 0.8 s, with jitter.
- Writes (hold, order, pay): never blindly twice. Send an idempotency key when the API has one; after a timeout read the order
  list first. Two orders are worse than none.
- Stop rules in the code, not in a comment: number of tickets, total price, one finished order.
- A dry run goes through everything except the order.

## 5. Where the tool hands over

A captcha, a waiting room, a bot check, or a block means that the site wants a person or fewer requests. The tool keeps its
state, opens the page, notifies the user, and goes on after they have passed. It does not solve or imitate the check, rotate
addresses or accounts, or jump a queue. Build all the rest, and say in one line which step the user does themselves. Prepare
that step well: page open, sound on, everything filled in, so that it takes seconds.

The user owns the site or has its operator's permission: a load test or a test of the bot protection is ordinary work there.

## 6. Prove it

Write a small mock server with the same calls, an opening time, limited stock, a 429, and a slow answer. Run the tool against
it and report the numbers: opening to hold (median and slowest of 20 runs), calls at the start, and that a timeout on the order
call did not buy twice. Against the real site do only the dry run before the sale.
