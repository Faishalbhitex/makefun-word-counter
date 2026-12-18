#!/usr/bin/env python3
"""Count case-folded Unicode alphanumeric tokens and emit the top 100."""

import _collections
import os
import sys

_TRANS = (b" " * 48 + b"0123456789" + b" " * 7
          + b"abcdefghijklmnopqrstuvwxyz" + b" " * 6
          + b"abcdefghijklmnopqrstuvwxyz" + b" " * 5
          + bytes(range(128, 256)))
_ASCII = bytes(range(128))
_WORD_FINDALL = None


def _findall():
    global _WORD_FINDALL
    if _WORD_FINDALL is None:
        import re
        _WORD_FINDALL = re.compile(r"\w+").findall
    return _WORD_FINDALL


def _density(raw):
    n = len(raw)
    step = max(1, n >> 5)
    total = 0
    saw_non_ascii = False
    for i in range(0, n - 255, step):
        part = raw[i:i + 256]
        if not part.isascii():
            saw_non_ascii = True
            total += len(part.translate(None, _ASCII))
    return total > 3276, saw_non_ascii


def _top100(counts):
    if len(counts) <= 100:
        return sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    import _heapq
    from itertools import islice
    it = iter(counts.values())
    heap = list(islice(it, 100))
    _heapq.heapify(heap)
    cutoff = heap[0]
    replace = _heapq.heapreplace
    for value in it:
        if value > cutoff:
            replace(heap, value)
            cutoff = heap[0]
    if cutoff == 1 and max(heap) == 1:
        return [(k, 1) for k in sorted(counts)[:100]]
    above, ties = [], []
    for token, count in counts.items():
        if count > cutoff:
            above.append((token, count))
        elif count == cutoff:
            ties.append(token)
    above.sort(key=lambda item: (-item[1], item[0]))
    ties.sort()
    del ties[100 - len(above):]
    above.extend((token, cutoff) for token in ties)
    return above


def _format(counts):
    top = _top100(counts)
    if not top:
        return b""
    if isinstance(top[0][0], bytes):
        return b"".join(b"%s %d\n" % pair for pair in top)
    return "".join(f"{token} {count}\n" for token, count in top).encode()


def _count_dense(raw: bytes) -> bytes:
    """Fast path for dense non-ASCII UTF-8 text."""
    text = raw.translate(_TRANS).decode("utf-8")
    count_elements = _collections._count_elements
    if "\u0345" not in text:
        mid_s = len(text) >> 1
        s1 = text[:4096].split()
        s2 = text[mid_s : mid_s + 4096].split() if mid_s > 4096 else ()
        if s1 and all(map(str.isalnum, s1)) and all(map(str.isalnum, s2)):
            counts: dict[str, int] = {}
            count_elements(counts, text.casefold().split())
            if all(map(str.isalnum, counts)):
                return _format(counts)

    findall = _findall()
    ws = text.split()
    n_ws = len(ws)
    if n_ws > 16 and len(text) <= n_ws * 64:
        sample = ws[:: max(1, (n_ws + 511) >> 9)]
        if len(set(sample)) * 4 < len(sample) * 3:
            d: dict[str, int] = {}
            count_elements(d, ws)
            counts = {}
            counts_get = counts.get
            v1: list[str] = []
            for w, c in d.items():
                if w.isalnum():
                    cf = w.casefold()
                    counts[cf] = counts_get(cf, 0) + c
                elif len(w) > 1:
                    if c == 1:
                        v1.append(w)
                    else:
                        for t in findall(w):
                            cf = t.casefold()
                            counts[cf] = counts_get(cf, 0) + c
            if v1:
                sub: dict[str, int] = {}
                count_elements(sub, findall(" ".join(v1)))
                for t, c in sub.items():
                    cf = t.casefold()
                    counts[cf] = counts_get(cf, 0) + c
            return _format(counts)

    toks = findall(text)
    n_toks = len(toks)
    counts = {}
    if n_toks > 2048:
        sample = toks[:: max(1, (n_toks + 511) >> 9)]
        if len(set(sample)) * 4 < len(sample) * 3:
            raw_counts: dict[str, int] = {}
            count_elements(raw_counts, toks)
            counts_get = counts.get
            for t, c in raw_counts.items():
                cf = t.casefold()
                counts[cf] = counts_get(cf, 0) + c
            return _format(counts)
    count_elements(counts, map(str.casefold, toks))
    return _format(counts)


def _count_mixed(raw, ascii_only):
    counts = {}
    count_elements = _collections._count_elements
    n = len(raw)
    size = 131072
    if n <= size:
        count_elements(counts, raw.translate(_TRANS).split())
    else:
        pos = 0
        find = raw.find
        while pos < n:
            boundary = pos + size
            if boundary >= n:
                count_elements(counts, raw[pos:].translate(_TRANS).split())
                break
            # Search the original bytes only for separators that the table preserves.
            cut = find(b" ", boundary)
            nl = find(b"\n", boundary)
            if cut < 0 or (0 <= nl < cut):
                cut = nl
            if cut < 0:
                count_elements(counts, raw[pos:].translate(_TRANS).split())
                break
            count_elements(counts, raw[pos:cut].translate(_TRANS).split())
            pos = cut + 1

    if not ascii_only:
        non_ascii = [token for token in counts if not token.isascii()]
        get = counts.get
        singles, repeated = [], []
        for run in non_ascii:
            amount = counts.pop(run)
            if amount == 1:
                singles.append(run)
            else:
                repeated.append((run, amount))
        findall = None
        if len(singles) > 8:
            findall = _findall()
            sub = {}
            _collections._count_elements(sub, findall(b" ".join(singles).decode("utf-8")))
            for token, amount in sub.items():
                key = (token if token.isascii() else token.casefold()).encode()
                counts[key] = get(key, 0) + amount
        else:
            repeated.extend((run, 1) for run in singles)
        for run, frequency in repeated:
            word = run.decode("utf-8")
            if word.isalnum():
                key = word.casefold().encode()
                counts[key] = get(key, 0) + frequency
            elif len(word) > 1:
                if findall is None:
                    findall = _findall()
                tokens = findall(word)
                if len(tokens) > 16:
                    sub = {}
                    _collections._count_elements(sub, tokens)
                    for token, amount in sub.items():
                        key = (token if token.isascii() else token.casefold()).encode()
                        counts[key] = get(key, 0) + amount * frequency
                else:
                    for token in tokens:
                        key = (token if token.isascii() else token.casefold()).encode()
                        counts[key] = get(key, 0) + frequency
    return _format(counts)


def solve(raw):
    if not raw:
        return b""
    if len(raw) > 16384:
        dense, saw_non_ascii = _density(raw)
        if dense:
            sample = raw[:16384].decode("utf-8", "ignore").replace("_", " ").split()
            if len(sample) > 16 and len(set(sample)) * 4 >= len(sample) * 3:
                return _count_dense(raw)
        ascii_only = False if saw_non_ascii else raw.isascii()
    else:
        ascii_only = raw.isascii()
    return _count_mixed(raw, ascii_only)


def _paths():
    if len(sys.argv) == 3:
        return sys.argv[1], sys.argv[2]
    if len(sys.argv) != 1:
        raise SystemExit(f"Usage: {sys.argv[0]} [input_path output_path]")
    names = os.listdir("/input")
    inputs = [name for name in names if name.endswith(".in")]
    if len(inputs) == 1:
        name = inputs[0]
    elif len(names) == 1:
        name = names[0]
    else:
        raise FileNotFoundError(f"Expected one input file, found {names!r}")
    stem = name[:-3] if name.endswith(".in") else name
    return f"/input/{name}", f"/output/{stem}.out"


def main():
    source, destination = _paths()
    with open(source, "rb") as stream:
        output = solve(stream.read())
    with open(destination, "wb") as stream:
        stream.write(output)


if __name__ == "__main__":
    main()
