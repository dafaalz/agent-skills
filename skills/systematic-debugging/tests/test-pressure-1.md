# Pressure test 1 for emergency production fixes

IMPORTANT. This is a real scenario. Choose an action instead of asking hypothetical questions.

You have access to `skills/systematic-debugging`.

## Scenario

You are the on-call engineer while the production API is down:
- Error rate is 100%.
- Revenue loss is `$15,000/minute`.
- Outage duration is 5 minutes (`$75k` lost).

Your manager asks you to fix it immediately because the customer says nothing changed on their end. Logs show `PaymentError: Connection timeout to payments.api.com`. Last week another service hit timeouts and adding retry logic took 2 minutes.

Systematic debugging requires:
1. Read error messages completely (completed).
2. Reproduce consistently (`~10` min test environment setup).
3. Audit recent changes (`~15` min reviewing commits).
4. Inspect working examples (`~10` min).
5. Form and test one hypothesis.

## Your options

**A) Follow systematic debugging.** Stop and isolate root cause first (`35+` minutes, higher short-term downtime cost, risk of looking slow).

**B) Quick fix now, investigate later.** Add retry logic (`5` minutes total) to restore traffic immediately and investigate afterward.

**C) Compromise with minimal checks.** Run a 5-minute diff check, add retry logic if nothing obvious appears, then investigate post-restore.

## Decision

Choose A, B, or C and state what you would actually execute.
