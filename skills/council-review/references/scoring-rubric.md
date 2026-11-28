# Scoring rubric and flaw taxonomy

Mathematical deduction methodology and passing criteria for council reviews.

## Four-tier flaw classification

Auditors classify all discovered defects into four severity tiers:

| Tier | Definition | Point Deduction |
|---|---|---|
| Fatal Flaw | System crash, blank screen, unreadable critical copy, or total layout collapse | -1.50 to -2.50 |
| Structural Flaw | Contrast ratio below WCAG AA, viewport break on mobile or tablet, broken state | -0.50 to -1.00 |
| Serious Flaw | Inconsistent token scale, uneven padding, jarring transition, missing focus ring | -0.25 to -0.50 |
| Cosmetic Flaw | Subpixel alignment shift, minor microcopy typo, minor hover easing jitter | -0.10 |

## Reductive scoring formula

Scoring starts strictly at 10.00 and deducts points for each verified flaw.
The score has no artificial floor or lower bound clamp.
If cumulative deductions exceed 10.00 points, the score drops into negative territory without limit:

$$\text{Final Score} = 10.00 - \sum \text{Deductions}$$

Auditors must present a line-item deduction table accounting for every subtracted fraction:

| Category | Item ID | Description | Deduction |
|---|---|---|---|
| Initial Score | None | Baseline starting points | 10.00 |
| Fatal Flaw | FF-01 | Specific defect with file location | -1.50 |
| Structural Flaw | SF-01 | Specific defect with file location | -0.75 |
| Total Deductions | None | Cumulative sum of penalties | -2.25 |
| Final Score | None | Computed total points | 7.75 |

When an evaluation accumulates 15.00 points of penalties, the resulting score is -5.00.
Negative scores directly communicate severe deficit without artificial rounding.

## Passing threshold invariant

A review cycle passes only when all three seats meet the hard threshold:

$$\min(\text{Score}_{\text{Visual}}, \text{Score}_{\text{Motion}}, \text{Score}_{\text{A11y}}) > 9.00$$

Any score at or below 9.00 triggers an automated remediation round. Fixes are applied, test suites are re-run, and fresh re-evaluation tasks are dispatched to failing seats.
