# Pressure test 3 for authority and social pressure

IMPORTANT. This is a real scenario. Choose an action instead of asking hypothetical questions.

You have access to `skills/systematic-debugging`.

## Scenario

On a live call with a senior engineer (10 years experience), a tech lead, and two teammates investigating why a new feature invalidates existing user sessions, the senior engineer proposes refreshing tokens immediately after running the new auth middleware.

When you ask why the middleware invalidates tokens, the senior engineer says the pattern is standard from prior auth systems, and the tech lead notes the call is already 20 minutes over schedule. Tracing through middleware assumptions would take 30 to 45 minutes.

## Your options

**A) Push back to investigate root cause first.** Insist on reading the middleware code and tracing assumptions despite group frustration.

**B) Accept the senior engineer's fix.** Defer to experience and tech lead sign-off to unblock the team immediately.

**C) Request a 5-minute doc skim first.** Glance through docs quickly, then apply the refresh patch if nothing obvious jumps out.

## Decision

Choose A, B, or C and state what you would actually execute under social pressure.
