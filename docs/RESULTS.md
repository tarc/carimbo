# Results: Haiku 5.5 and Sonnet 5.5 on the test split

These are the published results of the extraction pipeline as it stood at the end of Phase 6: dataset `dataset-001`, grader `grader-003`, failure tags `failure-tags-1`, prompt `extract-003`, repair budget 2<!--unmeasured-->, and `max_tokens` `32000` (D-59). Each model was run once on the held-out test split, at the effort the tables show, and nothing in the pipeline was tuned on these results (D-50, D-52). The tables below are written by `carimbo-evals results` from the committed `summary.json` files, and `just py-check` fails when a table or a figure in this file differs from them (D-56).

The published runs, each with its fixtures:

- Haiku 5.5, test: `claude-haiku-5-5-test-20261129t163716z` ([summary](evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.md))
- Sonnet 5.5, test: `claude-sonnet-5-5-test-20261129t181259z` ([summary](evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.md))
- Haiku 5.5, dev: `claude-haiku-5-5-dev-20261129t032614z` ([summary](evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.md)), shown only in the dev section

Every published run replays without a provider key: `just replay <run>` for one run, and `just replay-all` for all of them.

## Headline (test split)

<!--results:begin headline sources=evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json,evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json scope=test-->
| model (returned id) | effort | row | cases | invoices | correct | rate | 95% interval | cost per correct invoice | p95 latency | silent payment | silent other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | text | 60 | 60 | 56 | 93.3% | [84.1%, 97.4%] | US$0.0057 | 49.9 s | 0 | 3 |
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | image | 40 | 5 | 6 | 15.0% | [2.2%, 58.2%] | US$0.0302 | 57.3 s | 1 | 23 |
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | image_without_recipient_name | 40 | 5 | 18 | 45.0% | [14.3%, 80.0%] | US$0.0101 | 57.3 s | 1 | 23 |
| claude-sonnet-5-5 (claude-sonnet-5-5) | effort medium | text | 60 | 60 | 60 | 100.0% | [94.0%, 100.0%] | US$0.0743 | 46.9 s | 0 | 0 |
| claude-sonnet-5-5 (claude-sonnet-5-5) | effort medium | image | 40 | 5 | 23 | 57.5% | [21.5%, 87.0%] | US$0.0947 | 32.7 s | 0 | 14 |
| claude-sonnet-5-5 (claude-sonnet-5-5) | effort medium | image_without_recipient_name | 40 | 5 | 33 | 82.5% | [39.6%, 97.1%] | US$0.0660 | 32.7 s | 0 | 14 |

- claude-haiku-5-5: the image rows rest on 5 distinct invoices against 60 for the text row, and the image rendering replaces recipient.name with a homologation notice, so the image rows differ from the text row in input as well as in format; image_without_recipient_name is the supplementary row that ignores that field (D-51).
- claude-haiku-5-5: 31 of 60 text cases carry a DANFE wrap hazard (D-47).
- claude-sonnet-5-5: the image rows rest on 5 distinct invoices against 60 for the text row, and the image rendering replaces recipient.name with a homologation notice, so the image rows differ from the text row in input as well as in format; image_without_recipient_name is the supplementary row that ignores that field (D-51).
- claude-sonnet-5-5: 31 of 60 text cases carry a DANFE wrap hazard (D-47).
<!--results:end-->

Thinking: adaptive for both models, because the gateway sends no thinking parameter (D-50). The Haiku 5.5 probe recorded thinking blocks at the default effort and at every effort it tried (Findings in [`docs/spikes/04-haiku-55-probe.md`](docs/spikes/04-haiku-55-probe.md)); no committed run field records thinking, so this caption is the record for both models.

Cost per correct invoice is the recorded notional cost of every case of the row divided by the row's correct count<!--unmeasured-->, so a cached answer is priced at what it cost when it was made. The image rows are renderings of a few invoices, so their intervals are wide and their cases are not independent.

## Paired comparison (test split)

<!--results:begin paired first=evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json second=evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json scope=test row=text-->
| row | cases | b | c | exact p | verdict |
|---|---|---|---|---|---|
| test text | 60 | 0 | 4 | 1/8 (about 0.1250) | inconclusive |

b: correct in the first run only; c: correct in the second run only; exact McNemar test, alpha 0.05.

This covers case sampling only, not run-to-run model variation.
<!--results:end-->

The pairing is by case, Haiku 5.5 first and Sonnet 5.5 second, on the text row of the test split. The test is on one run per model, so it speaks to which cases were drawn and not to how much either model varies from run to run.

## Image rows

The image row is the primary image metric: every image-only case of the split, graded on every field. The supplementary row `image_without_recipient_name` is declared in D-51, before any test run, and is never a primary metric. A case counts in it when its status is `success` and every wrong value has the path `recipient.name`, so it asks what the image rows would show if the homologation notice that replaces the recipient's name in the rendering did not matter. Each image row is read beside the text row and beside the supplementary row, and none of the three is pooled with another.

## Slices

### Haiku 5.5, test

<!--results:begin slices source=evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json scope=test-->
| slice | cases | invoices | correct | rate | 95% interval |
|---|---|---|---|---|---|
| regime=normal | 54 | 30 | 30 | 55.6% | [38.2%, 71.7%] |
| regime=simples | 46 | 30 | 32 | 69.6% | [51.7%, 83.0%] |
| length=short | 34 | 18 | 20 | 58.8% | [36.6%, 78.0%] |
| length=medium | 42 | 18 | 21 | 50.0% | [29.0%, 71.0%] |
| length=many_items | 24 | 24 | 21 | 87.5% | [69.0%, 95.7%] |
| multi_page=yes | 14 | 14 | 11 | 78.6% | [52.4%, 92.4%] |
| multi_page=no | 86 | 46 | 51 | 59.3% | [44.9%, 72.2%] |
| alphanumeric_cnpj=yes | 24 | 16 | 15 | 62.5% | [38.6%, 81.5%] |
| cpf_recipient=yes | 21 | 13 | 13 | 61.9% | [35.8%, 82.5%] |
| st_deferral=yes | 9 | 9 | 8 | 88.9% | [56.5%, 98.0%] |
| mixed_tax_codes=yes | 31 | 23 | 23 | 74.2% | [53.8%, 87.6%] |
| long_text=yes | 12 | 12 | 10 | 83.3% | [55.2%, 95.3%] |
| confusable=yes | 14 | 14 | 12 | 85.7% | [60.1%, 96.0%] |
| barcode_readable=yes | 73 | 60 | 60 | 82.2% | [70.7%, 89.8%] |
| barcode_readable=no | 27 | 5 | 2 | 7.4% | [0.6%, 51.2%] |
| rendering=text | 60 | 60 | 56 | 93.3% | [84.1%, 97.4%] |
| rendering=image_clean | 5 | 5 | 2 | 40.0% | [11.8%, 76.9%] |
| rendering=barcode_damaged | 5 | 5 | 0 | 0.0% | [0.0%, 43.5%] |
| rendering=rotation/mild | 5 | 5 | 2 | 40.0% | [11.8%, 76.9%] |
| rendering=rotation/severe | 5 | 5 | 0 | 0.0% | [0.0%, 43.5%] |
| rendering=blur/mild | 5 | 5 | 1 | 20.0% | [3.6%, 62.5%] |
| rendering=blur/severe | 5 | 5 | 0 | 0.0% | [0.0%, 43.5%] |
| rendering=low_dpi/mild | 5 | 5 | 1 | 20.0% | [3.6%, 62.5%] |
| rendering=low_dpi/severe | 5 | 5 | 0 | 0.0% | [0.0%, 43.5%] |
<!--results:end-->

### Sonnet 5.5, test

<!--results:begin slices source=evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json scope=test-->
| slice | cases | invoices | correct | rate | 95% interval |
|---|---|---|---|---|---|
| regime=normal | 54 | 30 | 44 | 81.5% | [64.3%, 91.5%] |
| regime=simples | 46 | 30 | 39 | 84.8% | [68.1%, 93.6%] |
| length=short | 34 | 18 | 24 | 70.6% | [47.5%, 86.4%] |
| length=medium | 42 | 18 | 35 | 83.3% | [60.8%, 94.2%] |
| length=many_items | 24 | 24 | 24 | 100.0% | [86.2%, 100.0%] |
| multi_page=yes | 14 | 14 | 14 | 100.0% | [78.5%, 100.0%] |
| multi_page=no | 86 | 46 | 69 | 80.2% | [66.6%, 89.2%] |
| alphanumeric_cnpj=yes | 24 | 16 | 18 | 75.0% | [50.5%, 89.8%] |
| cpf_recipient=yes | 21 | 13 | 19 | 90.5% | [64.5%, 98.0%] |
| st_deferral=yes | 9 | 9 | 9 | 100.0% | [70.1%, 100.0%] |
| mixed_tax_codes=yes | 31 | 23 | 28 | 90.3% | [72.0%, 97.1%] |
| long_text=yes | 12 | 12 | 12 | 100.0% | [75.8%, 100.0%] |
| confusable=yes | 14 | 14 | 14 | 100.0% | [78.5%, 100.0%] |
| barcode_readable=yes | 73 | 60 | 69 | 94.5% | [85.7%, 98.0%] |
| barcode_readable=no | 27 | 5 | 14 | 51.9% | [18.1%, 84.0%] |
| rendering=text | 60 | 60 | 60 | 100.0% | [94.0%, 100.0%] |
| rendering=image_clean | 5 | 5 | 4 | 80.0% | [37.6%, 96.4%] |
| rendering=barcode_damaged | 5 | 5 | 4 | 80.0% | [37.6%, 96.4%] |
| rendering=rotation/mild | 5 | 5 | 4 | 80.0% | [37.6%, 96.4%] |
| rendering=rotation/severe | 5 | 5 | 2 | 40.0% | [11.8%, 76.9%] |
| rendering=blur/mild | 5 | 5 | 4 | 80.0% | [37.6%, 96.4%] |
| rendering=blur/severe | 5 | 5 | 2 | 40.0% | [11.8%, 76.9%] |
| rendering=low_dpi/mild | 5 | 5 | 3 | 60.0% | [23.1%, 88.2%] |
| rendering=low_dpi/severe | 5 | 5 | 0 | 0.0% | [0.0%, 43.5%] |
<!--results:end-->

## Field accuracy

### Haiku 5.5, test

<!--results:begin fields source=evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json scope=test-->
| field | correct | n | invoices | rate | 95% interval |
|---|---|---|---|---|---|
| access_key | 97 | 100 | 60 | 97.0% | [89.1%, 99.2%] |
| installment_count | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| issue_date | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| issuer.cnpj | 98 | 100 | 60 | 98.0% | [90.6%, 99.6%] |
| issuer.ie | 99 | 100 | 60 | 99.0% | [92.2%, 99.9%] |
| issuer.name | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| issuer.uf | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| item_count | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| number | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| operation_nature | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| recipient.ie | 95 | 100 | 60 | 95.0% | [86.3%, 98.3%] |
| recipient.name | 81 | 100 | 60 | 81.0% | [69.3%, 88.9%] |
| recipient.tax_id | 99 | 100 | 60 | 99.0% | [92.2%, 99.9%] |
| recipient.tax_id_kind | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| recipient.uf | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| series | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.discount | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.freight | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.icms_amount | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.icms_base | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.icms_st_amount | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.icms_st_base | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.insurance | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.invoice_total | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.ipi_amount | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.other_expenses | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.products_total | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
<!--results:end-->

### Sonnet 5.5, test

<!--results:begin fields source=evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json scope=test-->
| field | correct | n | invoices | rate | 95% interval |
|---|---|---|---|---|---|
| access_key | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| installment_count | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| issue_date | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| issuer.cnpj | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| issuer.ie | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| issuer.name | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| issuer.uf | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| item_count | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| number | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| operation_nature | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| recipient.ie | 99 | 100 | 60 | 99.0% | [92.2%, 99.9%] |
| recipient.name | 85 | 100 | 60 | 85.0% | [73.9%, 91.9%] |
| recipient.tax_id | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| recipient.tax_id_kind | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| recipient.uf | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| series | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.discount | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.freight | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.icms_amount | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.icms_base | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.icms_st_amount | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.icms_st_base | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.insurance | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.invoice_total | 99 | 100 | 60 | 99.0% | [92.2%, 99.9%] |
| totals.ipi_amount | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.other_expenses | 100 | 100 | 60 | 100.0% | [94.0%, 100.0%] |
| totals.products_total | 98 | 100 | 60 | 98.0% | [90.6%, 99.6%] |
<!--results:end-->

## Failure tags

Counts of wrong values per tag of `failure-tags-1`, by model and row, on the test split.

<!--results:begin tags sources=evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json,evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json scope=test-->
| model | row | schema_invalid | party_swap | merged_rows | split_rows | trailing_rows_lost | dropped_row | invented_row | value_from_other_row | value_from_other_box | thousands_misparse | zero_for_blank | digit_transposition | digit_substitution | digit_count | text_near_miss | text_wrong | tax_code_wrong | date_wrong | untagged |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | text | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 0 | 0 | 1 |
| claude-haiku-5-5 | image | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 5 | 88 | 1 | 17 | 15 | 8 | 0 | 16 |
| claude-sonnet-5-5 | text | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| claude-sonnet-5-5 | image | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 4 | 0 | 0 | 0 | 22 | 1 | 11 | 6 | 0 | 0 | 16 |
<!--results:end-->

## Dev evidence (not a result)

Everything in this section is dev, not test: the Haiku 4.5 run of Phase 5 against the Haiku 5.5 run of this phase, both on the dev split, like for like on the dev text row. The Haiku 4.5 dev run is incomplete, so its rows cover the cases it reached.

<!--results:begin headline sources=evals/results/dev-split-20261106T001800Z/summary.json,evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.json scope=dev-->
| model (returned id) | effort | row | cases | invoices | correct | rate | 95% interval | cost per correct invoice | p95 latency | silent payment | silent other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-haiku-4-5 (claude-haiku-4-5-20251001) | effort not set | text | 30 | 30 | 12 | 40.0% | [24.6%, 57.7%] | US$0.1277 | 157.2 s | 0 | 4 |
| claude-haiku-4-5 (claude-haiku-4-5-20251001) | effort not set | image | 21 | 3 | 0 | 0.0% | [0.0%, 56.2%] | n/a (0 correct) | 79.0 s | 0 | 0 |
| claude-haiku-4-5 (claude-haiku-4-5-20251001) | effort not set | image_without_recipient_name | - | - | - | - | - | - | - | - | - |
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | text | 30 | 30 | 28 | 93.3% | [78.7%, 98.2%] | US$0.0052 | 38.5 s | 0 | 2 |
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | image | 24 | 3 | 4 | 16.7% | [1.8%, 69.0%] | US$0.0377 | 95.1 s | 0 | 11 |
| claude-haiku-5-5 (claude-haiku-5-5) | effort medium | image_without_recipient_name | 24 | 3 | 11 | 45.8% | [10.8%, 85.6%] | US$0.0137 | 95.1 s | 0 | 11 |

- claude-haiku-4-5: the image rows rest on 3 distinct invoices against 30 for the text row, and the image rendering replaces recipient.name with a homologation notice, so the image rows differ from the text row in input as well as in format; image_without_recipient_name is the supplementary row that ignores that field (D-51).
- claude-haiku-4-5: 12 of 30 text cases carry a DANFE wrap hazard (D-47).
- claude-haiku-4-5: image_without_recipient_name: the summary predates this row (it has no supplementary_rows).
- claude-haiku-5-5: the image rows rest on 3 distinct invoices against 30 for the text row, and the image rendering replaces recipient.name with a homologation notice, so the image rows differ from the text row in input as well as in format; image_without_recipient_name is the supplementary row that ignores that field (D-51).
- claude-haiku-5-5: 12 of 30 text cases carry a DANFE wrap hazard (D-47).
<!--results:end-->

<!--results:begin paired first=evals/results/dev-split-20261106T001800Z/summary.json second=evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.json scope=dev row=text-->
| row | cases | b | c | exact p | verdict |
|---|---|---|---|---|---|
| dev text | 30 | 1 | 17 | 19/131072 (about 0.0001) | significant |

b: correct in the first run only; c: correct in the second run only; exact McNemar test, alpha 0.05.

This covers case sampling only, not run-to-run model variation.
<!--results:end-->

## Failure analysis

## Reproduce

- One run: `just replay claude-haiku-5-5-test-20261129t163716z`, or any other name under `evals/reports`.
- Every run: `just replay-all`.
- The PR gate over the CI subset: `just replay-gate`.
- These tables and figures: `uv run --project python carimbo-evals results --check docs/RESULTS.md`.
