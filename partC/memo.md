# Part C — Casual register for six Indic languages: recommendation

**Recommendation: ship (c) prompt-engineering for launch, and gate each language on measured evidence. Keep (a) SFT as the week-2 fallback, seeded by reviewer-approved outputs. Do not build (b).** If the review data only supports Hindi and Kannada, launch those two and hold the other four.

**Assumptions** (each one changes the answer if false)
1. The main model is open-weights, ≤ 8B, and already writes all six languages competently. Only the register is wrong.
2. Without an API budget, any synthetic "casualized" data has to come from models we run on the A100, most likely the main model itself, prompted.
3. "Casual" means everyday spoken register in native script, with the English loanwords people actually use. It does not mean romanized Hinglish. Product should confirm this on day 1, because it changes every prompt and every rating.
4. A reviewer rating takes ~1 min per blind pair (read two replies, pick the more natural one, flag any meaning change).

**The key argument.** Under assumption 2, the SFT data for (a) is prompted output from the same model. So (a) can only *distil* what (c) already achieves; it cannot exceed it in capability. It buys consistency and a shorter prompt, not a better register. (b) needs the same data, adds a second model whose Indic generation at ≤1B is weaker than the main model's, adds a full extra generation pass per reply, and creates a new failure mode: the rewriter changing meaning. So (c) comes first in every scenario. (a) is worth it only if (c) works but is inconsistent.

**Back-of-envelope**
- *Reviewer: the real bottleneck.* 10 h/week × 3 weeks = 30 h ≈ 1,800 pair ratings, and only for hi + kn. Budget: day-1 test 100 pairs (~2 h); prompt iteration 3 rounds × 200 pairs (~10 h); judge calibration 300 items (~5 h); final launch eval 2 × 200 pairs (~7 h); 6 h slack. Ta, te, bn and mr get **zero** native ratings.
- *Compute is not a constraint.* SFT data for (a): 5k pairs × 6 languages × ~300 tokens ≈ 9M generated tokens. At ~2,000 tok/s batched on an A100 that is ~1.3 h. A LoRA pass over 9M tokens × 2 epochs at ~3k tok/s is ~1.7 h. The A100 is idle most of the 2 weeks either way.
- *Serving cost of (c).* About 3 few-shot exemplars × ~80 words per language add a few hundred prompt tokens per request (more on a tokenizer with a high Indic premium, see Part A). With prefix caching the shared system prompt is prefilled once, so the marginal cost is close to 0. Even without it, prompt tokens are cheap: in the Part B log, bs 24 prefilled 86k prompt tokens in ~12 s but took ~49 s to decode 12k output tokens.
- *(b) serving cost.* It re-generates every reply: about +100% decode tokens through a second model and +1 network hop of latency.

**Success metric (per language, blind pairwise, native reviewer):** casual output preferred over the current output in **≥ 70%** of 200 pairs, **and** meaning-change or factual-error flags in **≤ 2%** of casual outputs. For the four languages with no reviewer, an open-model judge counts only if its agreement with the reviewer on hi + kn is **Cohen's κ ≥ 0.6**. Even then, say in the launch review that it is a judge, not a native speaker.

**Kill criterion:** by **day 5**, if the best prompt variant is below **60%** preference or above **5%** meaning flags on hi + kn, abandon prompt-only and switch to (a). Seed (a) with the outputs the reviewer approved plus reviewer-written examples, not raw prompted output, because that is exactly what failed. If the judge's κ is below 0.6 by **day 8**, stop trying to validate ta / te / bn / mr and propose launching only hi + kn.

**Day-1 experiment:** take 50 real user prompts each in Hindi and Kannada. Generate replies with the current system prompt and with casual-prompt v1 (register instruction + 3 exemplars the reviewer writes in the first hour). The reviewer rates the 100 blind pairs (~2 h). Output: preference rate and meaning-flag rate per language, plus prompt-token overhead per request. That one table decides whether day 5's kill criterion is even close.
