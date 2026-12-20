# Futoshiki Blitz — Fastest Inequality Grid Solver

[![make.fun bounty](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/IqbalRebel21/musecloe-futoshiki-20261220/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/IqbalRebel21/musecloe-futoshiki-20261220/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

`main.py` (Python 3.13, standard library only) reads a batch of
Futoshiki puzzles from `/input/<id>.in` (or
`$MAKEFUN_INPUT_DIR`) and writes the solved grids to
`/output/<id>.out` (or `$MAKEFUN_OUTPUT_DIR`). Run by hand with no
input directory present, it reads standard input and writes standard
output, so the brief's sample check works too.

## Algorithm

Variants were benchmarked against each other on the practice file
(and its dihedral symmetries) and on generated minimal-clue
puzzles; the shipped combination was the fastest measured:

- **Bitmask domains** — bit `v` of a cell's mask means value `v+1`
  is still possible.
- **Queue-driven propagation** — a pending-cell bitmask drives the
  work: a singleton value leaves its row and column, and every
  inequality trims the smaller cell below the larger cell's maximum
  and the larger cell above the smaller cell's minimum, so bounds
  travel through empty cells and along inequality chains (this
  cascade also derives the longest-chain bounds, so no separate
  precomputation is needed).
- **Hidden singles with dirty units** — a value occurring in only
  one cell of a row/column is forced there; only rows/columns whose
  cells changed since their last scan are rescanned. Hidden singles
  cut the search tree by more than 10× versus queue propagation
  alone in benchmarking; naked pairs were measured and dropped
  (they cost more time than the nodes they save).
- **MRV branching** — branch on the cell with fewest remaining
  values, ties broken by inequality degree (bucket-sorted scan
  order), values tried largest first; both choices measurably
  shrank the search tree.
- Per-size tables (peers, units, bit/unit masks) are cached across
  the batch; input is parsed in one `map(int, data.split())` pass
  and output written in one write.

## Verification

- All three public examples (brief, edges, 31-puzzle practice)
  reproduce the reference outputs exactly.
- Fuzzed against a random Latin-square generator with varied given
  / inequality densities (including 8×8 with no givens, no
  inequalities, and few givens with many inequalities): every
  output checked for row/column permutations, givens, and
  inequalities.
- Also solved generated minimal-clue unique puzzles (no clue
  removable without a second solution) at sizes 6–8.

## License

MIT — see `LICENSE`.
