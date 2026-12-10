# AI usage

> **Draft. Chandra: rewrite this in your own words before submitting.** It has to describe what *you* checked and understood. The facts below are accurate for the first build session.

**What AI did.** The first version of this repo was built in one session by Claude (Anthropic), working as an agent with a shell. It read the brief and the starter kit and wrote all of the code, the tests and the first drafts of every write-up (A1–A4, Part B answers, Part C memo, NOTEBOOK entries 1–20). It also ran every experiment whose output is committed in `partA/results/` and `partB/capacity_output.md`.

**Where AI was useful**
- Turning the B1 arithmetic into a check against every log row, which is how the decimal-GB vs GiB ambiguity got settled by data instead of by assumption.
- Setting up the A2 ablations as one-switch-at-a-time experiments with a reproduction gate, so each delta is attributable to a single flaw.

**Where AI was wrong or misleading**
- It first treated `24 / ITL` as a third independent goodput for B3. It is a decode-only rate that excludes ~12 s of prefill (NOTEBOOK #8).
- Its first `fertility_fixed.py` inferred "parallel" from equal line counts, which is exactly the mistake the v0 report made (NOTEBOOK #13).
- It did not predict the direction of the lowercasing effect (NOTEBOOK #16).
- It wrote one wrong expected value in a test (NOTEBOOK #14), and named a module so that it would have shadowed a library.
- The ~29 s "recompute cost" in B2 is the AI's attribution, not a measurement. It is flagged as unverified in the answer.

**What I verified myself** [Chandra to fill: which numbers you re-derived by hand, which scripts you re-ran, what you changed and why]

**What I would not defend without re-checking** [Chandra to fill]
