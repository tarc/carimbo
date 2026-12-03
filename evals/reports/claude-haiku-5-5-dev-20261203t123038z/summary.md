# Run 20261203T123038Z-bbd1cb

- models: claude-haiku-5-5
- cases: 54 (success 45, validation_failed 9)
- cost: US$0.00000000 incurred, US$0.29505769 notional, 0 unpriced (notional)
- cache: 75/75 answered attempts from the cache
- tokens in/out: 206167/438442
- model latency: p50 21363 ms, p95 63867 ms (original latency, also on a replay)
- validation_failed (caught): 9
- grader: grader-003, tolerance 0.00

## Correct invoices

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| dev text (dev) | 30 | 30 | 0 | 28 | 0.9333 | [0.7868, 0.9815] |
| dev image (dev) | 24 | 3 | 0 | 4 | 0.1667 | [0.0177, 0.6900] |
| dev pooled (dev) | 54 | 30 | 0 | 32 | 0.5926 | [0.4162, 0.7480] |

supplementary, not a primary metric: dev image_without_recipient_name 11/24 correct (3 invoices, 0 excluded), rate 0.4583, 95% interval [0.1076, 0.8558]

- dev text: 12 of 30 cases carry a DANFE wrap hazard (see D-47)

## Rendering

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| dev rendering=text (dev) | 30 | 30 | 0 | 28 | 0.9333 | [0.7868, 0.9815] |
| dev rendering=image_clean (dev) | 3 | 3 | 0 | 1 | 0.3333 | [0.0615, 0.7923] |
| dev rendering=barcode_damaged (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev rendering=rotation/mild (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev rendering=rotation/severe (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev rendering=blur/mild (dev) | 3 | 3 | 0 | 2 | 0.6667 | [0.2077, 0.9385] |
| dev rendering=blur/severe (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |
| dev rendering=low_dpi/mild (dev) | 3 | 3 | 0 | 1 | 0.3333 | [0.0615, 0.7923] |
| dev rendering=low_dpi/severe (dev) | 3 | 3 | 0 | 0 | 0.0000 | [0.0000, 0.5615] |

## Items

| scope | true rows | predicted rows | matched | precision | recall | F1 | all values correct |
|---|---|---|---|---|---|---|---|
| overall | 900 | 900 | 899 | 0.9989 [0.9963, 1.0000] | 0.9989 [0.9963, 1.0000] | 0.9989 [0.9963, 1.0000] | 0.9256 [0.8590, 1.0000] |
| dev (dev) | 900 | 900 | 899 | 0.9989 [0.9963, 1.0000] | 0.9989 [0.9963, 1.0000] | 0.9989 [0.9963, 1.0000] | 0.9256 [0.8590, 1.0000] |

## Silent errors

| scope | success cases | invoices | silent | rate | 95% interval | payment | other |
|---|---|---|---|---|---|---|---|
| overall | 45 | 30 | 13 | 0.2889 | [0.1583, 0.4674] | 0 | 13 |
| dev (dev) | 45 | 30 | 13 | 0.2889 | [0.1583, 0.4674] | 0 | 13 |

## Key source

- overall: barcode_agreed 29 of 38, model_fallback 3 of 16
- dev: barcode_agreed 29 of 38, model_fallback 3 of 16

## Repair effect

First pass is what repair budget 0 yields on the same first answers, not an independent repair-0 run (D-66).

- overall: first pass 30 of 54 correct, final 32 of 54, 2 fixed, 1 damaged of 12 repaired
- dev: first pass 30 of 54 correct, final 32 of 54, 2 fixed, 1 damaged of 12 repaired

## Failure tags

| tag | values | cases |
|---|---|---|
| party_swap | 2 | 1 |
| dropped_row | 1 | 1 |
| invented_row | 1 | 1 |
| value_from_other_row | 13 | 3 |
| digit_substitution | 52 | 11 |
| digit_count | 2 | 2 |
| text_near_miss | 8 | 8 |
| text_wrong | 17 | 9 |
| tax_code_wrong | 9 | 6 |
| untagged | 25 | 5 |

130 wrong values, 25 untagged, tag list failure-tags-1

## Cases

| case_id | status | fields | attempts | hits | findings | total delta | cost | latency ms | trace id |
|---|---|---|---|---|---|---|---|---|---|
| nfe-0001 | success | 27/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00228833 | 182 | 32e57537156d28a774aaf96b1270125d |
| nfe-0002 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00175770 | 182 | ae7be7f284864599d233fce2567131fe |
| nfe-0004 | success | 27/27 | 1 | 1/1 | 0E/3W | 0.00 | 0.00274933 | 94 | 3c7033b8476a39c8f684601757bee4eb |
| nfe-0007 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00228095 | 110 | d0d71831e79b6c16792fb3d2b4e7c18c |
| nfe-0011 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00287495 | 74 | 01ebd8cdbc9539478fe6a3a58749d7e4 |
| nfe-0017 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00338183 | 86 | 92bc881fd6738adaafd661b95e05b24e |
| nfe-0023 | success | 26/27 | 1 | 1/1 | 0E/8W | 0.00 | 0.00509945 | 94 | b7caf0105b9d75288b6669c69d3a3eba |
| nfe-0024 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.00631622 | 85 | e9b42a97a526a4f21fbd187f356fa6bb |
| nfe-0026 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00439095 | 89 | 97cd752e5ecc4e208d4d55d62716b6a6 |
| nfe-0027 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00471920 | 91 | 4ea36cfc604973b6b3bfa34ab986a9c0 |
| nfe-0029 | success | 27/27 | 1 | 1/1 | 0E/33W | 0.00 | 0.00598745 | 81 | 5fd76c67caa5b1f80d739a01268ac379 |
| nfe-0033 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00720958 | 88 | 4797df7785adea0f0fabc6d046a42d20 |
| nfe-0037 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00833320 | 99 | 2d6c41d7de29e791c28a59190baa890d |
| nfe-0038 | success | 27/27 | 1 | 1/1 | 0E/8W | 0.00 | 0.01218445 | 98 | 571ecb95ed71bc3f6d8c385d595fc4e8 |
| nfe-0042 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00746645 | 79 | 2b3fd05c73ddc9929e498b68946732b5 |
| nfe-0047 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00186295 | 78 | abc63e7c672bbae3d18ff0d3616098bf |
| nfe-0048 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00256945 | 78 | cb9930f73a78e193be50df218f3687c6 |
| nfe-0053 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00258258 | 80 | 89cdf713e1af2e6813069b81e9e5a202 |
| nfe-0057 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00226970 | 78 | 587ec9cc8cfab0e3b204db1c66de37d5 |
| nfe-0059 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00267070 | 95 | 8d648408b0c66c9ef4644d119f5392ec |
| nfe-0060 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00491983 | 85 | 18e7fc20b32951e37f7844b89fbf69a4 |
| nfe-0061 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00365345 | 79 | 077491736367e59f15155aa2c4e1dd2e |
| nfe-0064 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00453283 | 85 | bedb9ebd23a143835f8b2bb72c687928 |
| nfe-0067 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00462183 | 81 | ded7d41b8f14ff18e80013385a32469a |
| nfe-0071 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00333545 | 83 | b7fcf5b5b2dbf0b8bfda68b83930ba89 |
| nfe-0077 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00668970 | 88 | 3e13b59f369181baeab3a6a83928441e |
| nfe-0079 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00647370 | 93 | 6c8151efe277bf47406d74b1b39de6a8 |
| nfe-0084 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00711458 | 84 | 84dd68201724968cde2e2e8f2f473c3a |
| nfe-0085 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00719820 | 77 | 8b28a8ece0d1181e743097be028e82b7 |
| nfe-0088 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00688458 | 84 | 922c02878f037514910bb831bf61168e |
| nfe-0091 | success | 26/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00228283 | 100 | 72a5948d12485b84fa76c5b9e580424e |
| nfe-0092 | success | 26/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00228983 | 83 | 93c29d60c03304ed11b51d215696f514 |
| nfe-0093 | success | 26/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00279833 | 264 | 8cf7543eeb47effbfc1916e774a90001 |
| nfe-0094 | success | 27/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00232133 | 305 | 5fa1036ff5a0437f40dfaa9b45dc56ab |
| nfe-0095 | success | 26/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00221533 | 280 | d11d545343dd4720110466414def188d |
| nfe-0096 | success | 26/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00222833 | 272 | a03588dab479f55b842853bee21f08b9 |
| nfe-0097 | validation_failed | 25/27 | 3 | 3/3 | 3E/1W | 0.00 | 0.00540235 | 242 | 1cb8ec988317e9d83c4995afe441eedb |
| nfe-0098 | success | 26/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00219183 | 267 | 6cf7131410af57f3005289fd7a4da9de |
| nfe-0123 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00266583 | 84 | 41fd782fd59baec7325ce79b355e1a96 |
| nfe-0124 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00342483 | 101 | 4688e3d2b633eb7da107bccdfb7ed2d2 |
| nfe-0125 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00486483 | 296 | 91b636604de5424fbd63b433e71612ed |
| nfe-0126 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.00526304 | 264 | dbee38c917adc2906508a520077a6dda |
| nfe-0127 | validation_failed | 27/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.00806255 | 276 | 7e2b3900e763d6c97db3c692faeaa54e |
| nfe-0128 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00302633 | 247 | bffe88a70ef59f0cd83e2b79ad59922c |
| nfe-0129 | validation_failed | 25/27 | 3 | 3/3 | 2E/0W | 0.00 | 0.00994305 | 249 | 771b84188743cdc27f15f9b36ae0af12 |
| nfe-0130 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00280383 | 298 | bd67f484b2bf74be88b133cc1780c5e2 |
| nfe-0139 | validation_failed | 27/27 | 3 | 3/3 | 2E/0W | 0.00 | 0.01129335 | 97 | 94498e6764f6445c2d18bef215846461 |
| nfe-0140 | validation_failed | 26/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.01180755 | 107 | 211aef5b18d29473c57ccea12b50e63d |
| nfe-0141 | validation_failed | 25/27 | 3 | 3/3 | 2E/0W | 0.00 | 0.01649035 | 113 | fd1865ea2e9fbace917f7ec709ef2579 |
| nfe-0142 | success | 25/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00457433 | 276 | 46d4293ab5550465d6628df5492aaead |
| nfe-0143 | validation_failed | 25/27 | 3 | 3/3 | 5E/0W | 0.00 | 0.01143755 | 284 | f975510ca47b7d586f7a06aa2e16fdad |
| nfe-0144 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.00783634 | 250 | e6dfdac8637d0f0426c37250de37f341 |
| nfe-0145 | validation_failed | 26/27 | 3 | 3/3 | 17E/0W | 0.00 | 0.01348535 | 239 | 3c97edd0ee9f0b40a15d21766c9763d7 |
| nfe-0146 | validation_failed | 27/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.01192885 | 258 | 6f9c14152bd1baf36ffaa59b38d49aab |
