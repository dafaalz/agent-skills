# English slop patterns

Load this catalog only in `detect` or `edit` mode when target text contains English prose.

## Editing principles for human drafts

Apply these principles in `edit` mode without ever relaxing `<HARD-GATE>`, `UNS-1`, `UNS-2`, or `UNS-13`:
- Make the minimum effective edit on human drafts; keep verified phrasing intact once slop, repetition, and tangled syntax are removed.
- Delete generic claims that apply unchanged to any company or codebase unless anchored to metrics or mechanisms already present in context (`UNS-6`).
- Show facts and cut commentary; preserve exact schema fields, status codes, latencies, and test numbers from the source input while deleting meta-remarks that label a point as important or subtle.
- Flag primary tells (formulaic contrasts, staged run-ups, forced triads, decorative dashes, mid-sentence colons, repetitive closers) on first sighting; flag secondary tells (stacked qualifiers, hyphenated pairs) only when corroborated in the same paragraph.
- Match user-supplied writing samples only within `<HARD-GATE>`, punctuation hygiene, and `UNS-13` bounds.

## Structural patterns to eliminate

| Pattern | Detection cues | Concrete fix |
|---|---|---|
| 1. Faux-insight setups | `What most people get wrong`, `Here is what nobody tells you`, `The uncomfortable truth is` | Delete setup and state the claim directly |
| 2. Colon reveals | `The best part: ...`, `The secret: ...`, `The kicker: ...` | Rewrite as one declarative sentence without a mid-sentence colon |
| 3. Interpretive metadiscourse | `That last part matters`, `The key point is`, `In other words`, `Let that sink in` | Delete editorial coaching and keep concrete evidence |
| 4. Fake-profound kickers | `Code is poetry`, `The best feature is no feature`, aphoristic closers | Delete kicker; end on final fact, status, or next command |
| 5. Rhetorical self-answers | `What if I told you`, `Think about it`, `Plot twist`, `Question? Answer.` | State the technical conclusion directly |
| 6. Dramatic fragmentation | `Fast. Scalable. Reliable.`, `X. And Y. And Z.` | Merge into one complete sentence naming the verified trait |
| 7. Synonym cycling | Rotating `the agent`, `the assistant`, `the tool`, `the helper` for one component | Pick one accurate technical noun and reuse it consistently |
| 8. Negative listing | `Not a library. Not a framework. A protocol.` | State directly what the subject is (`A state-sync protocol`) |
| 9. Fake-strong verbs | `Serves as a centralized hub for`, `acts as a catalyst`, `functions as a cornerstone` | Use an active root verb (`The service routes requests`) |
| 10. Weasel attribution | `Experts agree`, `studies show`, `widely regarded as` | Cite the named RFC, benchmark, or dataset, or delete the claim |
| 11. Compulsive wrap-ups | `Overall`, `In conclusion`, `To summarize`, `All in all` | Delete wrap-up; terminate on last metric, status, or next action |
| 12. Nominalizations | `conduct an analysis of`, `perform verification of`, `conduct the execution of`, `make an assessment of`, `make a modification to`, `perform an evaluation of`, `facilitate the implementation of`, `make a determination`, `perform configuration of`, `provide confirmation of`, `provide an explanation of`, `perform an inspection of`, `conduct an investigation of`, `achieve optimization of` | Replace with direct active root verbs (`analyze`, `verify`, `execute`, `assess`, `modify`, `evaluate`, `implement`, `determine`, `configure`, `confirm`, `explain`, `inspect`, `investigate`, `optimize`) |
| 13. Process narration | `After reviewing the codebase`, `Upon closer inspection`, `In this section we will examine` | Delete workflow narration and state the finding directly |
| 14. Inanimate agency | `the script wants to`, `the function believes`, `the database hopes` | State literal execution (`The validator checks email fields`) |
| 15. Cosmetic participial tails | `, ensuring seamless integration`, `, highlighting the importance of`, `, fostering collaboration` | Delete cosmetic `-ing` tails; retain participial clauses that specify causal preconditions or failure guards (`preventing split-brain writes`) |
| 16. False ranges | `ranging from simple scripts to enterprise platforms`, `from beginners to architects` | Name the exact supported targets directly |
| 17. Formulaic contrasts | `not just X, but Y`, `not only X, but also Y`, `despite challenges, X grows` | State facts directly; preserve dual-invariant guarantees (`prevents both concurrent writes and stale reads`) |
| 18. Formulaic frames | `In today's fast-paced world`, `In an era of rapid advancement`, `The future looks bright` | Open on the technical subject and close on the next action |
| 19. Wrong-reader recaps | Rebuilding shared thread background before stating the decision at the bottom | Lead with the decision and include only decision-changing proof |
| 20. Linking-verb avoidance | `boasts`, `features`, `serves as`, `stands as` instead of `is`, `are`, `has` | Use plain linking verbs (`The repo has unit test coverage`) |
| 21. Staged dialectic arcs | `On one hand... On the other hand... The path forward lies in balancing both` | Collapse to one direct statement of mechanism and trade-off |
| 22. Faux-humility pivots | `While workloads inevitably diverge`, `Though no silver bullet exists`, `That brings us to` | Delete concession shell and state the measured constraint |
| 23. Periphrastic calques | `interrogate the state space`, `empirical witness`, `operational terrain`, `braided dependency graph` | Replace with `test state transitions`, `reproduction trace`, `production environment`, `cyclic dependencies` |

## Banned words and marketing fluff

| Banned term | Concrete replacement |
|---|---|
| `additionally` / `furthermore` | `also`, `next`, or start a new sentence |
| `crucial` / `vital` / `paramount` | `needed`, `required`, or state the exact failure risk |
| `delve` / `dive deep` | `explore`, `inspect`, `read`, `analyze` |
| `enduring` / `testament to` | `proves`, `demonstrates`, `lasts` |
| `enhance` / `foster` | `improve`, `speed up`, `support` |
| `garner` / `showcase` | `get`, `collect`, `show`, `display` |
| `interplay` / `intricate` | `interaction`, `complex`, `detailed` |
| `landscape` (abstract) | `market`, `system`, `codebase`, `context` |
| `pivotal` / `cornerstone` | `main`, `key`, `primary` |
| `tapestry` | `base`, `foundation`, `mix` |
| `underscore` / `highlight` | `stress`, `show`, `prove` |
| `vibrant` / `breathtaking` | `active`, `dense`, or state exact traits |
| `utilize` / `leverage` | `use` |
| `facilitate` / `empower` | `help`, `enable` |
| `seamless` / `holistic` | `direct`, `unified`, `integrated` |
| `elevate` / `supercharge` | `improve`, `accelerate` |
| `embark` / `journey` | `begin`, `build`, `run` |
| `game changer` / `this is huge` / `changes everything` | state the exact measurable benefit |
| `realm` / `sphere` | `field`, `area`, `domain`, `codebase` |
| `beacon` / `lighthouse` | `guide`, `reference`, `standard` |
| `multifaceted` / `nuanced` | `complex`, `varied`, or name the factors |
| `meticulous` / `painstaking` | `detailed`, `thorough`, `checked` |
| `ever-evolving` / `dynamic` | `changing`, `active`, `updated` |
| `robust` / `resilient` (marketing only) | `stable`, `fault-tolerant`, `tested` |
| `cutting-edge` / `state of the art` | `recent`, `modern`, or state the release year |
| `unlock` / `unleash` | `open`, `access`, `enable` |
| `revolutionary` / `next-level` / `next-generation` | `modern`, `updated`, or state the exact capability |

## Domain term protection and metaphor translations

Preserve literal engineering terms (`UNS-12`) when denoting real mechanisms (`attack vector`, `interrupt vector`, `vector database`, `evacuate pods`, `evacuating collector`, `Double Ratchet`, `coverage ratchet`, `Amazon Bedrock`, `silicon substrate`, `project scaffolding`, `test harness`, `programming paradigm`, `API surface`). Replace only figurative business or marketing uses:

| Figurative marketing metaphor | Concrete replacement |
|---|---|
| `API surface` (sales copy) | `endpoints`, `exported functions` |
| `vector` (business strategy) | `method`, `direction` |
| `paradigm` (buzzword) | `pattern`, `approach` |
| `scaffolding` (non-code prose) | `template`, `boilerplate` |
| `substrate` (abstract business) | `base`, `foundation` |
| `wedge` (GTM or sales) | `entry point`, `initial feature` |
| `bedrock` (non-AWS or non-Minecraft) | `core platform`, `runtime` |
| `harness` (non-testing) | `runner`, `execution wrapper` |
| `ratchet` (non-crypto or non-gate) | `tightening threshold`, `metric rule` |
| `evacuate` (non-cluster or non-GC) | `migrate`, `drain` |
| `flywheel` / `north star` | `operational metric`, `target objective` |
| `gold-plating` | `unneeded scope`, `speculative work` |

## Empty adverbs and filler phrases

Delete these tokens unless they carry literal technical meaning:
- **Empty adverbs.** `just`, `literally`, `honestly`, `simply`, `actually`, `truly`, `fundamentally`, `importantly`, `crucially`, `inherently`, `inevitably`.
- **Filler phrases.** `at the end of the day`, `when it comes to`, `at its core`, `the reality is`, `the truth is`, `in terms of`, `with regard to`, `going forward`, `in this article`, `let us dive in`.
