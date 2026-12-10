# AI usage

I built this with Claude (Anthropic) running as an agent with a shell. To be upfront: it wrote most of the code, the tests and the first drafts of every write-up, and it ran the experiments whose outputs are committed in `partA/results/` and `partB/capacity_output.md`. I set the direction, went through the results and the write-ups, and checked them before submitting.

## Where it helped

- Turning the B1 arithmetic into a check against every row of the log. That is how the "24 GB = 10^9 or 2^30 bytes?" question got settled by the data instead of by me picking one.
- Setting up the A2 ablations so that only one thing changes per run, with a gate that has to reproduce the original 1.27 / 7.45 numbers first. Without that gate I wouldn't trust any of the deltas.
- Boilerplate: the CLI scripts, the bootstrap CI and the tests.

## Where it got things wrong

- It first counted `24 / ITL` as a third independent goodput for B3. It isn't: it's a decode-only rate and leaves out about 12 s of prefill (NOTEBOOK #8).
- Its first `fertility_fixed.py` assumed two files were parallel because they had the same number of lines, which is exactly the mistake the original report made (NOTEBOOK #13).
- It guessed wrong on which way lowercasing would move the English numbers (NOTEBOOK #16).
- Smaller things: one wrong expected value in a test, and a module name that would have shadowed the `tokenizers` library (NOTEBOOK #14).

## What I'd re-check before defending it

- **The ~29 s "recompute" cost in B2.** It's an attribution that fits the numbers, not a measurement. Only the preemption counter in B4 would confirm it.
- **The fp8 KV-cache prediction in B2** (~495 tok/s at batch 48). It comes from the roofline model fitted on the log, not from a run. It also assumes fp8 KV doesn't hurt output quality.
- **MuRIL as the Indic-aware tokenizer in A3.** It's an encoder vocabulary, so it shows what an Indic vocab can achieve, not what we would actually serve. Sarvam-1 would have been the better pick, but its files were on a host I couldn't reach.
