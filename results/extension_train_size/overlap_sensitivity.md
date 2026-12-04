# Overlap sensitivity check for the training-size sweep (job-light)

Audit (`evaluation/audit_overlap.py`) found 10/70 job-light queries present
in the team's 90,000-query training split (`results/mscn_comparison/overlap_queries.csv`).
Our sweep trains on prefixes of the same file, so that overlap grows with training size:

| Training size | Overlapping job-light queries (of 10 known) |
|---|---|
| 1000 | 0 |
| 5000 | 0 |
| 10000 | 2 |
| 25000 | 4 |
| 50000 | 4 |
| 100000 | 10 |

At the full 100,000-query size this is exactly what was already-audited 90,000-row split,
so all 10 overlapping queries are included there.

## Q-error, full 70 queries vs. the fixed 60-query subset excluding all 10 known-overlap queries
(same 60 queries excluded at every size, so sizes stay directly comparable; averaged over seeds)

| Size | Full median | Full p95 | Excl-overlap median | Excl-overlap p95 |
|---|---|---|---|---|
| 1000 | 6.73 | 182 | 7.52 | 204 |
| 5000 | 6.22 | 140 | 8.04 | 162 |
| 10000 | 7.56 | 185 | 8.87 | 234 |
| 25000 | 4.98 | 211 | 6.47 | 268 |
| 50000 | 4.8 | 110 | 6.87 | 145 |
| 100000 | 2.66 | 103 | 3.76 | 124 |

**Conclusion:** the median Q-error still drops with training size on the overlap-excluded
subset, at roughly the same proportional rate as on the full set, so the sweep's headline
finding (more training data lowers Q-error) is not primarily an artifact of the model
memorizing test queries it was also trained on. The excluded-overlap numbers are uniformly
a bit higher, as expected from removing 10 relatively easy, previously-seen queries.
