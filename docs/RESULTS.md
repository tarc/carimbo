# Results: Haiku 5.5 and Sonnet 5.5 on the test split

These are the published results of the extraction pipeline as it stood at the end of Phase 6: dataset `dataset-001`, grader `grader-003`, failure tags `failure-tags-1`, prompt `extract-003`, repair budget 2<!--unmeasured-->, and `max_tokens` `32000` (D-59). Each model was run once on the held-out test split, at the effort the tables show, and nothing in the pipeline was tuned on these results (D-50, D-52). The tables below are written by `carimbo-evals results` from the committed `summary.json` files, and `just py-check` fails when a table or a figure in this file differs from them (D-56).

The published runs, each with its fixtures:

- Haiku 5.5, test: `claude-haiku-5-5-test-20261129t163716z` ([summary](evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.md))
- Sonnet 5.5, test: `claude-sonnet-5-5-test-20261129t181259z` ([summary](evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.md))
- Haiku 5.5, dev: `claude-haiku-5-5-dev-20261129t032614z` ([summary](evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.md)), shown only in the dev section

Every published run replays without a provider key: `just replay <run>` for one run, and `just replay-all` for all of them.

The Phase 7 runs, each with its fixtures, are reported in the Phase 7 section below, against the Phase 6 runs above:

- Haiku 5.5, dev, barcode on: `claude-haiku-5-5-dev-20261203t123038z` ([summary](evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.md))
- Haiku 5.5, dev, repair budget 0<!--unmeasured-->, an independent sample: `claude-haiku-5-5-dev-repair0-20261203t174116z` ([summary](evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/summary.md))
- Haiku 5.5, test, barcode on: `claude-haiku-5-5-test-20261203t151033z` ([summary](evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.md))
- Sonnet 5.5, test, barcode on: `claude-sonnet-5-5-test-20261203t153815z` ([summary](evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.md))
- Haiku 5.5, eight decision cases, recipient guard on: `decisions-claude-haiku-5-5-20261203t144003z` ([summary](evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.md))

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

This section describes failures and proposes no change to the pipeline: the prompt, the schema, the validators and the repair loop stay as measured, and any fix is designed in Phase 7 from dev evidence only (D-52). Failures are read with `failure-tags-1` (D-43, frozen by D-48), which gives each wrong value one tag. A silent error is a case that ended `success`, so no validator or repair stopped it, and still carries a wrong value; it is payment-related when the wrong value is a payment value (the access key, the CNPJ, the invoice total, an item total, an installment date or amount). Every count below is read from the committed `summary.json` files and checked by `just py-check`.

### Haiku 5.5

**Text row.** 56<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/cases int--> text cases are correct (93.3%<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/rate pct1-->, 95%<!--unmeasured--> interval [84.1%, 97.4%]<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/ci95 cipct1-->). The wrong values on the row are `digit_substitution` 1<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:text:digit_substitution int-->, `text_near_miss` 1<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:text:text_near_miss int-->, `text_wrong` 1<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:text:text_wrong int--> and `untagged` 1<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:text:untagged int-->. Reading the four cases in the summary: one is the row's only `validation_failed` case, a unit price of a long invoice whose last digit was wrong, and the repair budget was spent without correcting it. The other three are `success` cases, so they are the row's silent errors (3<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @silent:test:text:other int--> outside payment values and 0<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @silent:test:text:payment int--> in them): a recipient.ie returned as null (the untagged value), and two item descriptions that differ from the printed text. The validators flagged the unit price and none of the other three.

**Image row.** 6<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/cases int--> image cases are correct (15.0%<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/rate pct1-->, interval [2.2%, 58.2%]<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/ci95 cipct1-->), on 5<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/invoices int--> invoices. The largest tags are `digit_substitution` 88<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:image:digit_substitution int-->, `text_near_miss` 17<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:image:text_near_miss int--> and `untagged` 16<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:image:untagged int-->, followed by `text_wrong` 15<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:image:text_wrong int--> and `tax_code_wrong` 8<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @tag:test:image:tax_code_wrong int-->.

- `digit_substitution` is a numeric or identifier value with the right number of digits and one digit wrong. Most of these are in item columns (quantity, unit price, total and the like); a few are in the access key, the issuer CNPJ, an installment amount and recipient.ie.
- `text_near_miss` is a name or description whose similarity to the expected text is at least 0.9<!--unmeasured-->; most of the values on this row are recipient.name values (see the confound below).
- `untagged` is a wrong value no rule of the list matches; 17<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /failure_tags/untagged int--> of the run's 156<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /failure_tags/wrong_values int--> wrong values are in the bucket, and apart from two recipient.ie values (one of them on the text row) they are item quantity, unit price and total values, the columns that field accuracy already reports one by one (D-48).

By rendering, the clean scan is correct on 2<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /slices/test/rendering=image_clean/correct int--> of 5<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /slices/test/rendering=image_clean/cases int--> cases and the damaged-barcode rendering on 0<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /slices/test/rendering=barcode_damaged/correct int--> of 5<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /slices/test/rendering=barcode_damaged/cases int-->, and each severe rendering (rotation, blur, low resolution) is correct on 0<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /slices/test/rendering=rotation~1severe/correct int-->, 0<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /slices/test/rendering=blur~1severe/correct int--> and 0<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /slices/test/rendering=low_dpi~1severe/correct int--> of its cases. Those slices are renderings of the same invoices, so they are not independent, and their intervals in the slices table are wide. The run has 11<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /counts/validation_failed int--> `validation_failed` cases, all but one of them on image cases, which is the validators and the repair loop working as designed: the failure was seen and reported.

**Silent errors.** Over the run, 27<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/silent int--> of 89<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/success_cases int--> `success` cases carry a wrong value (30.3%<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/rate pct1-->, interval [20.1%, 43.0%]<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/ci95 cipct1-->): 1<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/payment int--> touches a payment value and 26<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /silent_errors/test/other int--> does not. Almost all of them are on the image row.

### Sonnet 5.5

**Text row.** 60<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/cases int--> text cases are correct (100.0%<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/rate pct1-->, interval [94.0%, 100.0%]<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/ci95 cipct1-->), with 0<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @silent:test:text:all int--> silent errors and no wrong value on any text case, so every tag count on the text row is zero.

**Image row.** 23<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/cases int--> image cases are correct (57.5%<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/rate pct1-->, interval [21.5%, 87.0%]<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/ci95 cipct1-->), on 5<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/invoices int--> invoices. The largest tags are `digit_substitution` 22<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @tag:test:image:digit_substitution int-->, `untagged` 16<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @tag:test:image:untagged int--> and `text_near_miss` 11<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @tag:test:image:text_near_miss int-->, followed by `text_wrong` 6<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @tag:test:image:text_wrong int--> and `value_from_other_box` 4<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @tag:test:image:value_from_other_box int-->, a value that belongs to another box or column of the same row. The untagged bucket holds 16<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /failure_tags/untagged int--> of the run's 61<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /failure_tags/wrong_values int--> wrong values, in item totals, quantities and unit prices and in two totals boxes. The run has 3<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /counts/validation_failed int--> `validation_failed` cases, all of them image cases. By rendering, the clean scan is correct on 4<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /slices/test/rendering=image_clean/correct int--> of 5<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /slices/test/rendering=image_clean/cases int--> cases, the damaged-barcode rendering on 4<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /slices/test/rendering=barcode_damaged/correct int--> of 5<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /slices/test/rendering=barcode_damaged/cases int-->, and the severe low-resolution rendering on 0<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /slices/test/rendering=low_dpi~1severe/correct int--> of 5<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /slices/test/rendering=low_dpi~1severe/cases int-->.

**Silent errors.** 14<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/silent int--> of 97<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/success_cases int--> `success` cases carry a wrong value (14.4%<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/rate pct1-->, interval [7.7%, 25.5%]<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/ci95 cipct1-->), 0<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/payment int--> of them in a payment value and 14<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /silent_errors/test/other int--> elsewhere, all on image cases.

### The image-row confound

The image rows are renderings of 5<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/invoices int--> invoices, up to eight renderings each, against 60<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/invoices int--> invoices for the text row, so one hard invoice moves the row by many cases: Haiku 5.5 reads no rendering of `nfe-0003` correctly, while Sonnet 5.5 reads some renderings of every image invoice. The image rendering also replaces recipient.name with a homologation notice that the model must look past, which the text layer does not. recipient.name is correct on 81<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /field_accuracy/recipient.name/correct int--> of 100<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /field_accuracy/recipient.name/n int--> cases for Haiku 5.5 and 85<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /field_accuracy/recipient.name/correct int--> of 100<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /field_accuracy/recipient.name/n int--> for Sonnet 5.5, and every wrong recipient.name of both runs is on an image case. None of those wrong names contains the notice's text, unlike the dev run of Phase 5: they are the recipient's name with a lost accent (the grader does not forgive one, D-42), a dropped prefix word or a cut to the first word, and a few misread letters. The supplementary row `image_without_recipient_name` (D-51) separates that field: Haiku 5.5 is correct on 18<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/correct int--> of 40<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/cases int--> cases (45.0%<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/rate pct1-->, interval [14.3%, 80.0%]<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/ci95 cipct1-->) against 6<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/cases int--> on the primary row, and Sonnet 5.5 on 33<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/correct int--> of 40<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/cases int--> (82.5%<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/rate pct1-->, interval [39.6%, 97.1%]<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /supplementary_rows/rows/test/image_without_recipient_name/ci95 cipct1-->) against 23<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/cases int-->. So the name explains part of the image failures for both models and not most of them: the supplementary row stays below the text row for both. The supplementary row is read beside the primary row and never in its place, and the intervals of the two models overlap on both image rows, so this document does not rank the models on images.

### The wrap hazard (D-47)

31<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @hazard_cases:test:text int--> of 60<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @row_cases:test:text int--> text cases carry a DANFE wrap hazard, for both models. Haiku 5.5 is correct on 29<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/any/correct int--> of 31<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/any/cases int--> text cases with a hazard and on 27<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/none/correct int--> of 29<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/none/cases int--> without one, so its text failures fall about evenly on both groups; of its two failures on hazard cases, one is a recipient.ie the wrap does not touch and the other the last digit of a large unit price. Both are on cases with the number-wrap hazard, which is correct on 12<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/number_wrap/correct int--> of 14<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /render_hazards/test/number_wrap/cases int--> cases, a hint that is too small to read as an effect. Sonnet 5.5 is correct on 31<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /render_hazards/test/any/correct int--> of 31<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /render_hazards/test/any/cases int--> cases with a hazard. The hazard stays a visible confound and is not what explains these failures.

### What the paired verdict shows

On the text row the exact paired test above is **inconclusive**: Sonnet 5.5 is correct on 60<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/text/correct int--> text cases and Haiku 5.5 on 56<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/correct int-->, and the test reads that gap as one case sampling alone could produce at the alpha stated under the table. It covers case sampling only. Each model ran once, so run-to-run variation is not measured, and the test says nothing about the image rows, which have no paired test and rest on 5<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/invoices int--> invoices. The cost of a correct invoice on the text row is US$0.0057<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @cost_per_correct:test:text usd4--> for Haiku 5.5 and US$0.0743<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @cost_per_correct:test:text usd4--> for Sonnet 5.5, with a p95 latency of 49.9 s<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json @p95_latency_ms:test:text sec1--> and 46.9 s<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json @p95_latency_ms:test:text sec1-->.

### What is not measured

- Replicates and a noise floor (MEAS-02): one run per model, so no estimate of run-to-run variation, and no comparison of a model with itself.
- A repair ablation (MEAS-01): the repair loop is on in both of these Phase 6 runs, and the counts of repaired cases say nothing about what it is worth. The Phase 7 section reports the first-pass view on dev.
- The image rows beyond 5<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/invoices int--> invoices, and any production DANFE: every case is synthetic and every DANFE a homologation document.
- The Phase 7 checks, the barcode-decoded access key and the recipient guard: none is in these Phase 6 numbers. The one further look at the holdout that D-52 pre-declared was taken in Phase 7 against these runs, and the Phase 7 section reports it (D-67).
- Thinking per case: no committed field records it, so the caption under the headline table is its only record.
- The Sonnet 5.5 run is the second attempt at the test split. The first stopped on a provider workspace spend limit, not on the model, and no case that had an answer was asked again: the 27<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /cache/hits int--> answered attempts of this run that were served from the cache are exactly the attempts the model had answered in the first attempt (D-61).

## Phase 7: deterministic checks

Phase 7 added two checks that code makes and a model cannot overrule: the access key read from the DANFE's `Code 128` barcode at intake (D-64), and a recipient guard on the agent (D-65). Both were designed from dev evidence and the Phase 3.1 dc-004 miss only, and D-64 stated before any Phase 7 look that the expected gain on the baseline models was small, because Haiku 5.5 already read `access_key` correctly on 54<!--fig evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.json /field_accuracy/access_key/correct int--> of 54<!--fig evals/reports/claude-haiku-5-5-dev-20261129t032614z/summary.json /field_accuracy/access_key/n int--> dev cases. This section reports what the runs measured, the null results included, each from a committed `summary.json`. The runs, their spend and their verdicts are also recorded in D-68.

### Where the access key came from

Every case records where its final key came from: `barcode_agreed` (the barcode decoded to a valid key and the model's key equals it), `barcode_corrected` (decoded, and the model's key was different, missing or not a string) or `model_fallback` (the barcode was unreadable, so the model's key stands). The model-fallback cases are reported as their own row, and their rate is not the barcode's rate.

**Haiku 5.5, dev.**

<!--results:begin key_source source=evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json scope=dev-->
| key source | cases | invoices | correct | rate | 95% CI |
|---|---|---|---|---|---|
| barcode_agreed | 38 | 30 | 29 | 76.3% | [58.7%, 88.0%] |
| model_fallback | 16 | 3 | 3 | 18.8% | [2.2%, 70.4%] |

Unassigned: 0 cases ran with the barcode on and have no key source.
The model's own key correct on 54 of 54 cases that carry one.
<!--results:end-->

On dev the barcode agreed with the model in 38<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /key_source/dev/rows/barcode_agreed/cases int--> cases and corrected it in none, because the model's own key was already right in every case. The 16<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /key_source/dev/rows/model_fallback/cases int--> `model_fallback` cases are the ones whose barcode was unreadable: they rest on 3<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /key_source/dev/rows/model_fallback/invoices int--> invoices, and 3<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /key_source/dev/rows/model_fallback/correct int--> of those cases are correct.

**Haiku 5.5, test.**

<!--results:begin key_source source=evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json scope=test-->
| key source | cases | invoices | correct | rate | 95% CI |
|---|---|---|---|---|---|
| barcode_agreed | 73 | 59 | 59 | 80.8% | [69.0%, 88.9%] |
| barcode_corrected | 2 | 2 | 2 | 100.0% | [34.2%, 100.0%] |
| model_fallback | 25 | 5 | 2 | 8.0% | [0.7%, 51.8%] |

Unassigned: 0 cases ran with the barcode on and have no key source.
The model's own key correct on 95 of 100 cases that carry one.
<!--results:end-->

On the test split the barcode agreed with the model in 73<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /key_source/test/rows/barcode_agreed/cases int--> cases, corrected the model's key in 2<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /key_source/test/rows/barcode_corrected/cases int--> and was unreadable in 25<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /key_source/test/rows/model_fallback/cases int-->. The fallback row rests on 5<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /key_source/test/rows/model_fallback/invoices int--> invoices, so its interval is wide and its cases are not independent.

**Sonnet 5.5, test.**

<!--results:begin key_source source=evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json scope=test-->
| key source | cases | invoices | correct | rate | 95% CI |
|---|---|---|---|---|---|
| barcode_agreed | 67 | 55 | 63 | 94.0% | [84.5%, 97.9%] |
| barcode_corrected | 8 | 7 | 7 | 87.5% | [50.5%, 98.0%] |
| model_fallback | 25 | 5 | 13 | 52.0% | [18.2%, 84.1%] |

Unassigned: 0 cases ran with the barcode on and have no key source.
The model's own key correct on 92 of 100 cases that carry one.
<!--results:end-->

On the test split the barcode agreed with the model in 67<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /key_source/test/rows/barcode_agreed/cases int--> cases, corrected the model's key in 8<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /key_source/test/rows/barcode_corrected/cases int--> and was unreadable in 25<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /key_source/test/rows/model_fallback/cases int-->, again on 5<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /key_source/test/rows/model_fallback/invoices int--> invoices.

`schema_valid_jsonschema` and `schema_valid_pydantic` grade the model's raw text, which the barcode substitution never edits (DECISIONS D-64), so a case that ends `success` after its key was substituted can show `schema_valid` false. The key source and the schema validity of one case are therefore read separately.

### Paired comparison with Phase 6 (test)

Each look is the one pre-declared at the test split for that model (D-52, D-67): the same cases, the same prompt and the Phase 6 answers served from the cache wherever the request was unchanged, so the exact McNemar test on the text row isolates the code change from model drift. The test covers case sampling only. A null result is a result, and both looks are reported as measured.

**Haiku 5.5.**

<!--results:begin paired first=evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json second=evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json scope=test row=text-->
| row | cases | b | c | exact p | verdict |
|---|---|---|---|---|---|
| test text | 60 | 0 | 1 | 1 (about 1.0000) | inconclusive |

b: correct in the first run only; c: correct in the second run only; exact McNemar test, alpha 0.05.

This covers case sampling only, not run-to-run model variation.
<!--results:end-->

The text row is correct on 57<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/text/cases int--> cases in the Phase 7 run against 56<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/text/cases int--> in Phase 6, and the verdict is **inconclusive**: one case is correct in the Phase 7 run only (`b = 0`, `c = 1`, exact `p = 1`), and it is nfe-0081. That case became correct on a new third attempt in `items[5].unit_price`, a field the barcode does not touch, so the flip is model variation on a re-asked attempt and is not credited to the barcode. The barcode did not move the held-out score on Haiku 5.5: `access_key` is correct on 97<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /field_accuracy/access_key/correct int--> of 100<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /field_accuracy/access_key/n int--> cases in both runs.

**Sonnet 5.5.**

<!--results:begin paired first=evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json second=evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json scope=test row=text-->
| row | cases | b | c | exact p | verdict |
|---|---|---|---|---|---|
| test text | 60 | 0 | 0 | 1 (about 1.0000) | no change |

b: correct in the first run only; c: correct in the second run only; exact McNemar test, alpha 0.05.

This covers case sampling only, not run-to-run model variation.
<!--results:end-->

The text row is correct on 60<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /headline/test/text/correct int--> of 60<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /headline/test/text/cases int--> cases in both runs and the verdict is **no change**: no case is correct in one run only (`b = 0`, `c = 0`, exact `p = 1`), and no case changed correctness or status. The Phase 6 Sonnet 5.5 run already ended with the right key in every case, so the final score had no headroom on this field: `access_key` is correct on 100<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /field_accuracy/access_key/correct int--> of 100<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /field_accuracy/access_key/n int--> cases in both runs.

**Image rows, descriptive only.** The exact test covers the text row, and the McNemar verdicts above say nothing about the image rows. For those rows `compare` prints descriptive lists of cases that improved, regressed or changed field, and no new statistic is applied, because the image cases are renderings of 5<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/image/invoices int--> invoices and are not independent samples (D-67). Haiku 5.5 is correct on 6<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /headline/test/image/cases int--> image cases in the Phase 7 run and in Phase 6 (6<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /headline/test/image/cases int-->), and the only case on any list is the text case nfe-0081. Sonnet 5.5 is correct on 23<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /headline/test/image/cases int--> image cases in the Phase 7 run and in Phase 6 (23<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/correct int--> of 40<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /headline/test/image/cases int-->), and every list is empty. The lists show no gain and no loss on the image rows.

**Where the barcode does show.** In the number of answered attempts, not in correct invoices. Haiku 5.5 answered 130<!--fig evals/reports/claude-haiku-5-5-test-20261203t151033z/summary.json /attempts/total int--> attempts against 132<!--fig evals/reports/claude-haiku-5-5-test-20261129t163716z/summary.json /attempts/total int--> in Phase 6 and Sonnet 5.5 answered 141<!--fig evals/reports/claude-sonnet-5-5-test-20261203t153815z/summary.json /attempts/total int--> against 150<!--fig evals/reports/claude-sonnet-5-5-test-20261129t181259z/summary.json /attempts/total int-->, which fits a corrected key being right at the first attempt where Phase 6 needed a repair attempt (checked case by case for the two corrected cases of Haiku 5.5, not for Sonnet 5.5). These counts describe the runs and are not a tested effect; the Haiku 5.5 count also includes the new attempts of nfe-0081.

### Repair effect on dev (MEAS-01)

<!--results:begin repair_effect source=evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json scope=dev-->
| row | cases | invoices | correct | rate | 95% CI |
|---|---|---|---|---|---|
| first pass (repair budget 0 on the same answers) | 54 | 30 | 30 | 55.6% | [38.2%, 71.7%] |
| final (repair budget 2) | 54 | 30 | 32 | 59.3% | [41.6%, 74.8%] |

Repaired cases: 12.
Fixed: 2 cases, 9 values.
Damaged: 1 cases, 6 values.

The first pass is attempt 0 graded like the final answer: what repair budget 0 yields on the same first answers, not an independent repair-0 run (D-66).
<!--results:end-->

The first-pass row is repair budget 0<!--unmeasured--> on the same first answers: the first attempt graded like the final answer, so it is paired with the final row by construction and costs nothing extra (D-66). On dev, Haiku 5.5 is correct on 30<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/first_pass/correct int--> of 54<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/first_pass/cases int--> cases at the first pass and 32<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/final/correct int--> at the end. Of the 12<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/repaired_cases int--> repaired cases, 2<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/repair_fixed int--> were fixed (wrong at the first pass, correct at the end) and 1<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/repair_damaged_cases int--> was damaged (correct at the first pass, wrong at the end). The gap is two cases on 30<!--fig evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json /repair_effect/dev/final/invoices int--> invoices, and no test is applied to it.

The optional literal run with repair budget 0<!--unmeasured--> is a separate, independent sample: its requests are not served from the cache (the budget is part of the cache key, D-66), so it is not paired with the repair-2 run, and its difference from that run mixes the repair budget with run-to-run drift that `compare` cannot separate.

<!--results:begin paired first=evals/reports/claude-haiku-5-5-dev-20261203t123038z/summary.json second=evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/summary.json scope=dev row=text-->
| row | cases | b | c | exact p | verdict |
|---|---|---|---|---|---|
| dev text | 30 | 2 | 1 | 1 (about 1.0000) | inconclusive |

b: correct in the first run only; c: correct in the second run only; exact McNemar test, alpha 0.05.

This covers case sampling only, not run-to-run model variation.
<!--results:end-->

The repair-0 run is correct on 30<!--fig evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/summary.json /headline/dev/pooled/correct int--> of 54<!--fig evals/reports/claude-haiku-5-5-dev-repair0-20261203t174116z/summary.json /headline/dev/pooled/cases int--> dev cases, the same total as the first-pass view, but the two are not the same cases, so the equal totals are consistent with the first-pass view and do not confirm it case by case. The paired verdict on the dev text row is inconclusive, over case sampling only. Whether repair improves accuracy is not settled by either view.

### The recipient guard on the decision run

One live run of the decision cases on Haiku 5.5 with the guard on (`decisions-claude-haiku-5-5-20261203t144003z`, US$0.00822860<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/run.json /spent_usd usd8-->). The same answers give two views: the model alone and the final decision with the guard. Final-decision accuracy is 8<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /accuracy/correct int--> of 8<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /accuracy/n int--> and model-alone accuracy is 8<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /model_accuracy/correct int--> of 8<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /model_accuracy/n int-->. The recipient guard checked 2<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /recipient_guard/checked int--> model approvals and overrode 0<!--fig evals/reports/decisions-claude-haiku-5-5-20261203t144003z/summary.json /recipient_guard/overridden int-->.

The guard overrides approvals only: a model approve of dc-004 becomes reject, and a model reject or escalate stands, so dc-004 is never approved (D-05, D-65). In this run the model itself rejected dc-004, so the branch taken is "a model reject stands" and the guard did not override anything. The live run therefore does not show the override: that is shown only by the scripted dc-004 end-to-end test and the golden responses, which hand the guard a model approve. What the live run measures is that Haiku 5.5 does not make the dc-004 mistake with this prompt, in one run with no replicates; the Phase 3.1 miss was on Haiku 4.5, so the model differs too, and model output is not reproducible run to run.

**The guard's limit.** A recipient misread as exactly the buyer's id passes the guard: it compares the extracted recipient tax id with the buyer's, so a misread that happens to equal the buyer's id is out of its reach (CONTEXT D-07). Nothing in this run tests that case.

### What Phase 7 does and does not show

- The barcode and the guard are in the pipeline and measured. On the held-out test split neither model's text-row verdict is significant: one inconclusive, one no change. The image rows have no test and show no change in either list.
- The two test looks were taken once per model and published whatever they showed. No run was chosen among several, and the test split has now been looked at twice per model in total, with no further look declared.
- Not measured: replicates and a noise floor (MEAS-02), so every comparison above covers case sampling only; decision evals at scale; a recipient misread as exactly the buyer's id; and any production DANFE, because every case is synthetic.

## Reproduce

- One run: `just replay claude-haiku-5-5-test-20261129t163716z`, or any other name under `evals/reports`.
- Every run: `just replay-all`.
- The PR gate over the CI subset: `just replay-gate`.
- These tables and figures: `uv run --project python carimbo-evals results --check docs/RESULTS.md`.
