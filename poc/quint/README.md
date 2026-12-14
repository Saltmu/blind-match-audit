# Same-number claim study

Optional simulation of the [synthetic relation ledger v1](../../doc/interaction-review.md#synthetic-relation-ledger-v1)
at e9fca16. Both repositories contain issue 123. The frozen manual cases
are D1 (A claimed, B free, explicitly read B → false) and D2 (A free,
B claimed, explicitly read B → true).

| Ledger | claims.qnt | Interpretation |
| --- | --- | --- |
| A1 / S1 | selected, chooseTarget | Selection clears previous results. No query before selection. |
| A2 / S2 | flags, change, query | Start both free. Reserve or release one. Capture both flags and the result at read time. |
| R1 | r1 | Compare with the selected repository in the saved snapshot even after a later change. |
| Mutation | faulty vs step | Only the result lookup changes. Number-only lookup breaks ties in favor of A. |

## Reproduction

From poc/quint with Node 24.22.3, Quint 0.35.0, TypeScript backend.
Install locally in a temporary prefix. No audit dependency or CI job.

```sh
prefix=$(mktemp -d)
npm install --prefix "$prefix" --ignore-scripts @informalsystems/quint@0.35.0
export PATH="$prefix/node_modules/.bin:$PATH"
quint --version
quint typecheck claims.qnt
quint test claims.qnt --backend=typescript --match=Replay
quint run claims.qnt --backend=typescript --seed=42 --max-samples=200 --max-steps=6 --invariant=r1 --step=step
# Expect exit 1 specifically for an r1 violation on this command.
quint run claims.qnt --backend=typescript --seed=42 --max-samples=200 --max-steps=6 --invariant=r1 --step=faulty
```

Both deterministic replays passed. The second expects a violation.
[Normal trace](step.txt) reached the sample limit with no violation,
D1 observed in 22/200 traces. [Mutant trace](faulty.txt) stopped on
trace 1 at transition 3. Environment failures or zero reachability would
leave this comparison unresolved. Sampling gives no exhaustive guarantee.

## Manual reconciliation

Start empty → reserve A → select B → query. D1 expects false.
In claims.qnt:40–41 normalReplay checks false and R1. Lines 42–43
check true and a broken R1 for the mutant. These are model tests.
At baseline 8aeb630 there was no application claim suite to map to.
The ledger's claims.test is illustrative. Application evidence remains
unknown, including D2. No product defect follows from this trace.

Additional scenarios from the counterexample: **0**. D1 was already
in the manual sample. Effort for this run was one 44-line model with
two replays, two initial type/parse corrections, two final simulations
(176 ms and 36 ms reported by Quint) and one manual trace comparison
against two cases. No human time study was conducted. The model omits
multiple issue numbers, concurrent updates and claim expiry. Keep it
as an optional example. Revisit adoption when longer operation histories
justify maintaining the mapping and a pinned toolchain.
