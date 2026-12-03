# Run 20261203T174117Z-59f686

- models: claude-haiku-5-5
- cases: 54 (success 40, validation_failed 14)
- cost: US$0.21909890 incurred, US$0.21909890 notional, 0 unpriced (notional)
- cache: 0/54 answered attempts from the cache
- tokens in/out: 506619/336874
- model latency: p50 17182 ms, p95 41009 ms (original latency, also on a replay)
- validation_failed (caught): 14
- grader: grader-003, tolerance 0.00

## Correct invoices

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| dev text (dev) | 30 | 30 | 0 | 27 | 0.9000 | [0.7438, 0.9654] |
| dev image (dev) | 24 | 3 | 0 | 3 | 0.1250 | [0.0104, 0.6608] |
| dev pooled (dev) | 54 | 30 | 0 | 30 | 0.5556 | [0.3817, 0.7168] |

supplementary, not a primary metric: dev image_without_recipient_name 9/24 correct (3 invoices, 0 excluded), rate 0.3750, 95% interval [0.0757, 0.8147]

- dev text: 12 of 30 cases carry a DANFE wrap hazard (see D-47)

## Rendering

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| dev rendering=text (dev) | 30 | 30 | 0 | 27 | 0.9000 | [0.7438, 0.9654] |
| dev rendering=image_clean (dev) | 3 | 3 | 0 | 1 | 0.3333 | [0.0615, 0.7923] |
| dev rendering=barcode_damaged (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev rendering=rotation/mild (dev) | 3 | 3 | 0 | 1 | 0.3333 | [0.0615, 0.7923] |
| dev rendering=rotation/severe (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev rendering=blur/mild (dev) | 3 | 3 | 0 | 1 | 0.3333 | [0.0615, 0.7923] |
| dev rendering=blur/severe (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev rendering=low_dpi/mild (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev rendering=low_dpi/severe (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |

## Items

| scope | true rows | predicted rows | matched | precision | recall | F1 | all values correct |
|---|---|---|---|---|---|---|---|
| overall | 900 | 900 | 897 | 0.9967 [0.9938, 1.0000] | 0.9967 [0.9938, 1.0000] | 0.9967 [0.9938, 1.0000] | 0.9256 [0.8544, 0.9984] |
| dev (dev) | 900 | 900 | 897 | 0.9967 [0.9938, 1.0000] | 0.9967 [0.9938, 1.0000] | 0.9967 [0.9938, 1.0000] | 0.9256 [0.8544, 0.9984] |

## Silent errors

| scope | success cases | invoices | silent | rate | 95% interval | payment | other |
|---|---|---|---|---|---|---|---|
| overall | 40 | 28 | 10 | 0.2500 | [0.1268, 0.4336] | 0 | 10 |
| dev (dev) | 40 | 28 | 10 | 0.2500 | [0.1268, 0.4336] | 0 | 10 |

## Key source

- overall: barcode_agreed 27 of 35, barcode_corrected 2 of 3, model_fallback 1 of 16
- dev: barcode_agreed 27 of 35, barcode_corrected 2 of 3, model_fallback 1 of 16

## Repair effect

First pass is what repair budget 0 yields on the same first answers, not an independent repair-0 run (D-66).

- overall: first pass 30 of 54 correct, final 30 of 54, 0 fixed, 0 damaged of 0 repaired
- dev: first pass 30 of 54 correct, final 30 of 54, 0 fixed, 0 damaged of 0 repaired

## Failure tags

| tag | values | cases |
|---|---|---|
| party_swap | 2 | 1 |
| dropped_row | 3 | 2 |
| invented_row | 3 | 2 |
| value_from_other_row | 36 | 1 |
| digit_substitution | 52 | 11 |
| digit_count | 2 | 2 |
| text_near_miss | 8 | 8 |
| text_wrong | 20 | 10 |
| tax_code_wrong | 10 | 5 |
| untagged | 34 | 12 |

170 wrong values, 34 untagged, tag list failure-tags-1

## Cases

| case_id | status | fields | attempts | hits | findings | total delta | cost | latency ms | trace id |
|---|---|---|---|---|---|---|---|---|---|
| nfe-0001 | success | 27/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00199680 | 8738 | f483c45313470d142cd92344955e1724 |
| nfe-0002 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00150130 | 5600 | f3fbf56c6d1692a5d333ad8c1090222f |
| nfe-0004 | success | 27/27 | 1 | 0/1 | 0E/3W | 0.00 | 0.00252960 | 10426 | 042ff417e91fccda19438074b93c015e |
| nfe-0007 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00205340 | 9402 | 499cc0f1f0ae4d7276e998798a5ccd93 |
| nfe-0011 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00270910 | 11606 | d032a516256117e238402ca2e045ef54 |
| nfe-0017 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00324780 | 16441 | 168e890c9346c2187e3b472a278fe70a |
| nfe-0023 | success | 27/27 | 1 | 0/1 | 0E/8W | 0.00 | 0.00536240 | 26256 | a0432990d743a44f589cb3de2631c4ac |
| nfe-0024 | validation_failed | 26/27 | 1 | 0/1 | 1E/0W | 0.00 | 0.00299410 | 13489 | 18ec2af01059ddab7853c0c67f1263e5 |
| nfe-0026 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00432070 | 20626 | b87f349875aac0c2ebaef9ecfd606b1f |
| nfe-0027 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00453510 | 21769 | 62944b28eedeb1373a527df9eb62af16 |
| nfe-0029 | success | 27/27 | 1 | 0/1 | 0E/33W | 0.00 | 0.00585310 | 28331 | 19a7fb0e068dea76c9cde0ae6311d752 |
| nfe-0033 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00666020 | 33449 | 1a5efb1299ae6fd13dbdfe883a72d82b |
| nfe-0037 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00811320 | 41105 | ae4e90673a4fcb47e23ca24fc8623d33 |
| nfe-0038 | success | 27/27 | 1 | 0/1 | 0E/8W | 0.00 | 0.01155710 | 57503 | 8a5be91ad1800ca3be2d4c685e27cfa9 |
| nfe-0042 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00716740 | 34367 | 1bd5fb010683f023c38e24de494bd2bf |
| nfe-0047 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00160050 | 6130 | 6f8d2c2ed12c7510a00a6ff85f1edb23 |
| nfe-0048 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00265830 | 12657 | da76e353eef19d8b71bba192175bc293 |
| nfe-0053 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00241220 | 10541 | 57b4b06b918ba8b499a433d551bb57e3 |
| nfe-0057 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00208320 | 8091 | 12d81e1f23e685f27a8b32f7289ee377 |
| nfe-0059 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00254100 | 10392 | e150fff7d4f218ec7ffc1934084215d5 |
| nfe-0060 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00503140 | 25523 | 5297da0cae811b801e26cee74cc3da7c |
| nfe-0061 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00334260 | 14275 | 9c9de4fb0007a64afa847aad5aacb075 |
| nfe-0064 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00422410 | 19522 | 377b21f190eaffbfac017ebd05d53f81 |
| nfe-0067 | validation_failed | 27/27 | 1 | 0/1 | 4E/0W | 0.00 | 0.00502390 | 28394 | 7715c3528ee273c6e9cad9a0575e4111 |
| nfe-0071 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00314820 | 13915 | ae33c942bd3622c50820e9212b913387 |
| nfe-0077 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00603890 | 29677 | fcd6b635a56dff9a8fe18b16def166a9 |
| nfe-0079 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00591950 | 29935 | 320c9c3b9023be554973097d31a9ccbf |
| nfe-0084 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00670300 | 30350 | fdd1400a1e795b6b3e446f6097cc526a |
| nfe-0085 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00681520 | 30673 | ec98be0f4289ea3342c84b6d3fd48660 |
| nfe-0088 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00669790 | 32095 | b35824bed9d0f8fc650e4f24dd319c76 |
| nfe-0091 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00193880 | 9498 | 7eba654f237b82609f714d59accf68df |
| nfe-0092 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00223180 | 11590 | d062d09c8b916e589acff6890695fe98 |
| nfe-0093 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00250380 | 13906 | 603c9f06df25f6fec6c783254dfeb14f |
| nfe-0094 | success | 27/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00197880 | 9520 | 261628d6f2eb74a3e494d462d7ceee91 |
| nfe-0095 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00218830 | 12442 | 904a9b2e68ca392f0c8b5e17ca8c4631 |
| nfe-0096 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00212880 | 11581 | 5bb82d797080e89cd7fc128c588b9914 |
| nfe-0097 | validation_failed | 25/27 | 1 | 0/1 | 3E/0W | 0.00 | 0.00293880 | 19271 | c9f8ec4c992edabc3b8f6f365d55719a |
| nfe-0098 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00196080 | 9512 | d8cebae2c6d1c998641874a5cf8693fc |
| nfe-0123 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00308030 | 16686 | be1382b41b2e078e8fb026fd3988fdc7 |
| nfe-0124 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00272480 | 15589 | df89c87ed1111328019f839386be60ce |
| nfe-0125 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00503180 | 31815 | 12653dcb73678c00517609a009aebb92 |
| nfe-0126 | validation_failed | 25/27 | 1 | 0/1 | 4E/0W | 0.00 | 0.00274730 | 14872 | f02ff080bb16488206d60f4e9ec80125 |
| nfe-0127 | validation_failed | 27/27 | 1 | 0/1 | 1E/0W | 0.00 | 0.00266180 | 14366 | a20b84a1e2328861dff0b2055e2db8c1 |
| nfe-0128 | validation_failed | 25/27 | 1 | 0/1 | 4E/0W | 0.00 | 0.00272680 | 14442 | 9b55f3c79669efae3ab19779152439a7 |
| nfe-0129 | validation_failed | 24/27 | 1 | 0/1 | 8E/0W | 0.00 | 0.00349030 | 23430 | 081ea7bc9236e41f751f2108275c9ab5 |
| nfe-0130 | validation_failed | 26/27 | 1 | 0/1 | 4E/0W | 0.00 | 0.00297480 | 17444 | c02e1116369020bb4e90e01f2656a014 |
| nfe-0139 | validation_failed | 27/27 | 1 | 0/1 | 1E/0W | 0.00 | 0.00424030 | 22460 | 31299f1bef77a7a206f9ac64f3dad91e |
| nfe-0140 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00607030 | 35893 | 9126b49449801018d65edc85e6dfc345 |
| nfe-0141 | validation_failed | 25/27 | 1 | 0/1 | 5E/0W | 0.00 | 0.00684030 | 41788 | 46807d26e6165df9dc1c8774248f45ea |
| nfe-0142 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00473280 | 26944 | e67784f6652772296ad92b517d6bde55 |
| nfe-0143 | validation_failed | 25/27 | 1 | 0/1 | 4E/0W | 0.00 | 0.00474980 | 27159 | d8990a3ea2ccbd1443bffc1de7165b3b |
| nfe-0144 | validation_failed | 26/27 | 1 | 0/1 | 1E/0W | 0.00 | 0.00443030 | 24662 | 233913199ec5094401c6e56990ec8059 |
| nfe-0145 | validation_failed | 25/27 | 1 | 0/1 | 18E/0W | 0.00 | 0.00520030 | 32513 | 28f45cebc111166d00ece6389e967c06 |
| nfe-0146 | validation_failed | 27/27 | 1 | 0/1 | 2E/0W | 0.00 | 0.00468580 | 26793 | 6634eab71e21b93136554d16bc20c650 |
