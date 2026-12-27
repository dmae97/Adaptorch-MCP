from __future__ import annotations

import random

from adaptorch_client.json_limits import max_nesting_exceeds


def _oracle_nesting_exceeds(text: str, limit: int) -> bool:
    depth = 0
    quoted = escaped = False
    for char in text:
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char in "[{":
            depth += 1
            if depth > limit:
                return True
        elif char in "]}":
            depth -= 1
    return False


def test_split_escape_utf8_and_negative_limit_match_oracle() -> None:
    cases = [
        "",
        "[]",
        "{}",
        "}\n{ba,]",
        "]" * 100 + "[" * 100,
        '{"k":"한글[{}]😀"}',
        '{"k":"' + "[" * 100 + '"}',
        '"' + "a" * 4095 + '\\"' + "[" * 70 + '"',
        '"' + "a" * 65534 + '\\"' + "[" * 70 + '"',
        '"' + "a" * 65535 + "[" * 70 + '"',
        "[" * 63 + "]]" + "[" * 3,
        "[" * 60 + "[]" * 10 + "[" * 5,
        '"' + '\\"' * 50 + "[" * 70 + '"',
        '\\\\"' + "[" * 70,
        '""' * 100 + "[" * 65,
        '{"x":"' + ('\\"[{}]' * 250) + '"}',
    ]
    for limit in (-1, 0, 1, 2, 5, 64):
        for text in cases:
            assert max_nesting_exceeds(text, limit) is _oracle_nesting_exceeds(text, limit)


def test_seeded_random_multibyte_matches_oracle() -> None:
    rng = random.Random(20261227)
    alphabet = list('[]{}"\\ab,:\n한😀')
    for _ in range(3_000):
        text = "".join(rng.choices(alphabet, k=rng.randint(0, 120)))
        for limit in (-1, 0, 1, 3, 5, 64):
            assert max_nesting_exceeds(text, limit) is _oracle_nesting_exceeds(text, limit)
