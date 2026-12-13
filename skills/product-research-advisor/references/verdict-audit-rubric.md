# Verdict audit rubric

Use this rubric in `Audit` mode (Step 4) when evaluating a 3-candidate verdict returned by an external frontier web AI model (ChatGPT, Claude, Gemini web). Maintain a skeptical, flaw-first stance and write findings to `$PRA_RUN_DIR/audit-report.md`.

## Audit dimensions

Evaluate every candidate (`#1`, `#2`, `#3`) and the surrounding rationale against these five checks:

1. **Budget and total cost of ownership.** Verify base price against the user's hard ceiling plus mandatory hidden costs (cables, USB-C to DisplayPort adapters, VESA mounts, shipping, regional taxes, seat minimums, or year-two renewal jumps). Flag any candidate that exceeds the hard cap without an explicit impossible-constraint pushback.
2. **SKU, model, and tier plausibility.** Verify whether named SKUs, panel specs, or SaaS pricing tiers correspond to real, currently sold regional variants rather than discontinued generations, China-only/US-only models, or mismatched sub-variants (for example IPS vs VA revisions sharing a similar model prefix). Flag any unverified claim explicitly.
3. **Ecosystem compatibility traps.** Check hardware or service compatibility against the user's declared environment:
   - Display and Mac/PC traps: macOS fractional HiDPI scaling blur on 27-inch 1080p or 24-inch 1440p panels, missing USB-C DP Alt Mode or insufficient Power Delivery wattage, HDMI 1.4 bandwidth caps on refresh rate or chroma subsampling, factory sRGB clamp availability vs oversaturated wide-gamut drift during light color grading.
   - Decision/service traps: payment gateway/currency fees, data residency limits, export/API lock-in, single-sign-on gating behind enterprise tiers, and cancellation notice windows.
4. **Ranking logic (`#1` vs `#2` and `#3`).** Verify that `#1` genuinely wins on the user's highest-ranked priorities rather than generic spec-sheet padding. Confirm `#2` and `#3` each state concrete reasons they lose to `#1` AND a specific scenario where picking them still makes sense. Reject flat "all three are great" hedging.
5. **Pre-checkout verification actionability.** Confirm the checklist names concrete checks (exact SKU code, included box cables, official warranty sticker/distributor, or billing/cancellation terms) rather than vague advice.

## Report output contract (`$PRA_RUN_DIR/audit-report.md`)

Open sentence 1 with the highest-severity verdict defect or an explicit verified-pass declaration. Group defects strictly under these severity tiers:
- **Fatal Flaw.** Recommended SKU/plan is discontinued, incompatible with the user's core hardware/stack without undisclosed expensive workarounds, or blows past the hard budget ceiling silently.
- **Structural Flaw.** Ranking contradicts stated interview priorities, `#2`/`#3` lack concrete loss reasons or crossover conditions, or impossible constraints were papered over with fabricated specs.
- **Serious Flaw.** Missing TCO accessories, unverified regional warranty/distributor status, or incomplete pre-checkout verification steps.
- **Cosmetic Flaw.** Formatting drift or verbose fluff that does not alter candidate viability.

Conclude `$PRA_RUN_DIR/audit-report.md` with a concise action decision (`Proceed with #1 after verifying checklist`, `Swap to #2/#3 based on <condition>`, or `Re-run external advisor with corrected constraint <X>`).
