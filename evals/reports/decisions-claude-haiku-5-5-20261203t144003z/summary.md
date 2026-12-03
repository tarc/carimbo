# Decision run 20261203T144003Z-cfabd0

- models: claude-haiku-5-5
- cases: 8 (decided 8)
- decision accuracy: 8/8 (1.000)
- cause accuracy (expected escalate): 4/4 (1.000)
- model decision accuracy: 8/8
- citations valid: 8/8 (0 uncited)
- guard: 0 overrides in 8 checked
- recipient guard: 0 overrides in 2 checked
- steps: total 16, median 2
- tool calls: 32 model, 12 guard
- cost: US$0.00822860 incurred, US$0.00822860 notional (0 unpriced)
- cache: 0/16 answered steps from the cache
- tokens in/out: 57341/4989
- grader: decision-grader-002, labels decision-labels-1

| case | expected | decision | correct | cause ok | citations ok | guard | rguard | steps | tool calls | incurred |
|---|---|---|---|---|---|---|---|---|---|---|
| dc-001 | approve | approve | true | - | true | pass | pass | 2 | 4 | 0.00091800 |
| dc-002 | reject | reject | true | - | true | pass | - | 2 | 4 | 0.00154360 |
| dc-003 | escalate/policy_warning | escalate/policy_warning | true | true | true | pass | - | 2 | 4 | 0.00094120 |
| dc-004 | reject | reject | true | - | true | pass | - | 2 | 4 | 0.00081760 |
| dc-005 | escalate/extraction_not_success | escalate/extraction_not_success | true | true | true | pass | - | 2 | 4 | 0.00066820 |
| dc-006 | escalate/over_limit | escalate/over_limit | true | true | true | pass | - | 2 | 4 | 0.00163750 |
| dc-007 | approve | approve | true | - | true | pass | pass | 2 | 4 | 0.00088450 |
| dc-008 | escalate/extraction_not_success | escalate/extraction_not_success | true | true | true | pass | - | 2 | 4 | 0.00081800 |
