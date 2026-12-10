"""Tokenizer registry (named tok_registry so it does not shadow the HF `tokenizers` package). Returns a function str -> list[int] (or list of units).

    gpt2, cl100k_base, o200k_base   tiktoken encodings (vocab downloaded on first use)
    hf:<repo_id>                    any Hugging Face tokenizer, special tokens off
    bytes                           UTF-8 bytes: a tokenizer with no merges (offline baseline)
    chars                           Unicode code points (offline baseline)
"""

TIKTOKEN = {"gpt2", "r50k_base", "p50k_base", "cl100k_base", "o200k_base"}


def load(spec):
    if spec == "bytes":
        return lambda s: list(s.encode("utf-8"))
    if spec == "chars":
        return lambda s: [ord(c) for c in s]
    if spec.startswith("hf:"):
        from transformers import AutoTokenizer

        tok = AutoTokenizer.from_pretrained(spec[3:])
        return lambda s: tok.encode(s, add_special_tokens=False)
    if spec in TIKTOKEN:
        import tiktoken

        enc = tiktoken.get_encoding(spec)
        # disallowed_special=() so text that happens to contain "<|endoftext|>" is counted, not rejected
        return lambda s: enc.encode(s, disallowed_special=())
    raise ValueError(f"unknown tokenizer spec: {spec}")
