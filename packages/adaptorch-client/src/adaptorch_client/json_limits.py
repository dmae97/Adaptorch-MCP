"""Portable JSON nesting bound, independent of the interpreter's C recursion limit."""

import re
from itertools import accumulate, islice
from typing import Final

from adaptorch_client.errors import AdaptOrchAPIError

MAX_JSON_DEPTH: Final = 64

# Everything that is not structure: quoted strings (escapes included, an unterminated
# string runs to the end like the quoted state it opens) and runs of other text. The
# possessive quantifiers never backtrack, so the scan stays linear on hostile input.
_NOT_STRUCTURE: Final = re.compile(r'"[^"\\]*+(?:\\.[^"\\]*+)*+"?|[^\[\]{}"]++', re.DOTALL)
_STEP_STR: Final = {"[": 1, "{": 1, "]": -1, "}": -1}.__getitem__
_STEP_BYTES: Final = {40: 1, 41: -1}.__getitem__
_BYTES_DEL_4: Final = bytes(b for b in range(256) if b not in b"[]{}")
_BYTES_DEL_5: Final = bytes(b for b in range(256) if b not in b'[]{}"')
_BYTES_TRANS: Final = bytes.maketrans(b"[{}]", b"(())")
_CHUNK: Final = 65_536
_ESCAPE_PROBE: Final = 4_096
_SMALL_STRIPPED: Final = 1_024
_DYCK_MAX_ROUNDS: Final = 10


def _exact_signed_str(structure: str, limit: int, depth: int = 0) -> bool:
    if limit < 0:
        for ch in structure:
            step = _STEP_STR(ch)
            depth += step
            if step == 1 and depth > limit:
                return True
        return False
    it = iter(structure)
    while chunk := tuple(map(_STEP_STR, islice(it, _CHUNK))):
        sums = tuple(accumulate(chunk, initial=depth))
        if max(sums) > limit:
            return True
        depth = sums[-1]
    return False


def _exact_signed_bytes(parens: bytes, limit: int, depth: int) -> tuple[bool, int]:
    it = iter(parens)
    while chunk := tuple(map(_STEP_BYTES, islice(it, _CHUNK))):
        sums = tuple(accumulate(chunk, initial=depth))
        if max(sums) > limit:
            return True, sums[-1]
        depth = sums[-1]
    return False, depth


def _dyck_step_signed(parens: bytes, limit: int, depth: int) -> tuple[bool, int]:
    """Advance signed nesting depth via adjacent ``()`` contraction.

    Removing disjoint ``()`` pairs preserves the signed running depth of every
    surviving character and lowers peak depth by at most 1 per round.
    """
    if not parens:
        return False, depth
    cur = parens
    rounds = 0
    max_rounds = min(limit - depth, _DYCK_MAX_ROUNDS)
    while rounds < max_rounds:
        nxt = cur.replace(b"()", b"")
        if len(nxt) == len(cur):
            opens = cur.count(b"(")
            end_depth = depth - (len(cur) - opens) + opens
            if end_depth > limit:
                return True, end_depth
            peak_lb = depth if depth > end_depth else end_depth
            if peak_lb + rounds <= limit:
                return False, end_depth
            break
        rounds += 1
        cur = nxt
        if not cur:
            return False, depth
    opens = cur.count(b"(")
    end_depth = depth + 2 * opens - len(cur)
    if depth + opens + rounds <= limit:
        return False, end_depth
    return _exact_signed_bytes(parens, limit, depth)


def max_nesting_exceeds(text: str, limit: int) -> bool:
    """Return whether any prefix opens more than ``limit`` unclosed containers.

    Brackets inside strings never count. Uses an upper-bound count check, a
    streaming escape-free byte translation with ``()`` contraction, and falls
    back to the possessive regex scan when escaped quotes are present.
    """
    if limit < 0:
        return _exact_signed_str(_NOT_STRUCTURE.sub("", text), limit)
    length = len(text)
    if length <= limit:
        return False
    if text.find('\\"', 0, min(length, _ESCAPE_PROBE)) == -1:
        opens = text.count("[")
        if opens <= limit and opens + text.count("{") <= limit:
            return False
        depth = 0
        in_string = False
        escaped_fallback = False
        for pos in range(0, length, _CHUNK):
            end = min(length, pos + _CHUNK)
            # Check one char past the chunk boundary for a split '\"' sequence.
            if text.find('\\"', pos, min(length, end + 1)) != -1:
                escaped_fallback = True
                break
            raw = text[pos:end].encode("utf-8", "surrogatepass")
            if not in_string and b'"' not in raw:
                parens = raw.translate(_BYTES_TRANS, _BYTES_DEL_4)
            else:
                projected = raw.translate(_BYTES_TRANS, _BYTES_DEL_5)
                if in_string:
                    projected = b'"' + projected
                in_string = (projected.count(b'"') & 1) == 1
                while True:
                    collapsed = projected.replace(b'""', b"")
                    if len(collapsed) == len(projected):
                        break
                    projected = collapsed
                parens = b"".join(projected.split(b'"')[::2]) if b'"' in projected else projected
            exceeded, depth = _dyck_step_signed(parens, limit, depth)
            if exceeded:
                return True
        if not escaped_fallback:
            return False
    stripped = _NOT_STRUCTURE.sub("", text)
    if len(stripped) <= limit:
        return False
    if len(stripped) < _SMALL_STRIPPED:
        return _exact_signed_str(stripped, limit)
    parens_b = stripped.encode("ascii").translate(_BYTES_TRANS)
    return _dyck_step_signed(parens_b, limit, 0)[0]


def require_json_depth(text: str) -> None:
    if max_nesting_exceeds(text, MAX_JSON_DEPTH):
        raise AdaptOrchAPIError("AdaptOrch JSON nesting exceeds 64 levels")
