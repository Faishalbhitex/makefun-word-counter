# makefun-word-counter

[![make.fun · u-anhtan7d123-fastest-word-counter-a6a9819d](https://make.fun/badge/u-anhtan7d123-fastest-word-counter-a6a9819d.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-word-counter-a6a9819d?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-word-counter-a6a9819d)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-word-counter-a6a9819d/Faishalbhitex/makefun-word-counter/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-word-counter-a6a9819d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-word-counter-a6a9819d)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-word-counter-a6a9819d/Faishalbhitex/makefun-word-counter/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-word-counter-a6a9819d?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-word-counter-a6a9819d)

Entry for the make.fun bounty "Fastest Word Counter".

`main.py` (Python 3.13, standard library only) reads the text from
`/input/<id>.in`, counts Unicode alphanumeric tokens case-folded with
`str.casefold()`, and writes the 100 most frequent `token count` lines
(ties in code point order) to `/output/<id>.out`. It works on bytes with
`bytes.translate` + `split()` + `Counter`, folding only the distinct
non-ASCII runs.
