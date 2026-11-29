# Run 20261129T032615Z-77aab2

- models: claude-haiku-5-5
- cases: 54 (success 45, validation_failed 9)
- cost: US$0.29505769 incurred, US$0.29505769 notional, 0 unpriced (notional)
- cache: 0/75 answered attempts from the cache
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
| nfe-0001 | success | 27/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00228833 | 9089 | 6f8d399250cb05f995b1d028b79c261a |
| nfe-0002 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00175770 | 6273 | 5a38a8618095dc27317f845843d0a067 |
| nfe-0004 | success | 27/27 | 1 | 0/1 | 0E/3W | 0.00 | 0.00274933 | 11003 | 9974990d683f169cd6f85d5c6a5b2d4f |
| nfe-0007 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00228095 | 8454 | d3a89d0b08381ec8b894ade3ff1758c5 |
| nfe-0011 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00287495 | 11625 | 010acaae29eefce1a1d6e28e8afa35e6 |
| nfe-0017 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00338183 | 16055 | 2ebfb19acf74fecb1656561d44143126 |
| nfe-0023 | success | 26/27 | 1 | 0/1 | 0E/8W | 0.00 | 0.00509945 | 23250 | 48c9064ac0db8951fbb82905d0dbc6f7 |
| nfe-0024 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00631622 | 31681 | 6f7d1277e96adefe3c5dd7334be3c088 |
| nfe-0026 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00439095 | 18519 | 20a4cc89f5c7e52b3889d2073ad814ef |
| nfe-0027 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00471920 | 21368 | 565b62c75adf101381712f404a862aaa |
| nfe-0029 | success | 27/27 | 1 | 0/1 | 0E/33W | 0.00 | 0.00598745 | 32417 | 03db128d9c78448095c0baed199f153e |
| nfe-0033 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00720958 | 35590 | d87f4964745fe64bf9ace2bece046fac |
| nfe-0037 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00833320 | 38472 | 356f13945b31f36eeaf51793924406ad |
| nfe-0038 | success | 27/27 | 1 | 0/1 | 0E/8W | 0.00 | 0.01218445 | 59171 | 7d862f941a62738e4b0e099ba212666b |
| nfe-0042 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00746645 | 33444 | 74e6de673d26c17b5f2c5e0fe638dfb9 |
| nfe-0047 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00186295 | 7793 | 751644de37a84e0ddda670830702b3c9 |
| nfe-0048 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00256945 | 9668 | 4478327178e7b185e57445a54debfac3 |
| nfe-0053 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00258258 | 9129 | c79d4c49dddbf5850f24487694175f7a |
| nfe-0057 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00226970 | 8943 | 42ba7029351fcaf68ed22c21a9c173d6 |
| nfe-0059 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00267070 | 9885 | 4ac93a07cbb69a21f0e8cf224c55341e |
| nfe-0060 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00491983 | 22223 | c5c29877632d4c4039e6f8732a8f3bf5 |
| nfe-0061 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00365345 | 15056 | 99bb4ead154ef4cc77c2ca2f0d134a4e |
| nfe-0064 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00453283 | 19488 | da8ba166daa475e05b5ecd7500e5f8fa |
| nfe-0067 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00462183 | 21970 | 387f100dcc372a8ef42c4100ba700b32 |
| nfe-0071 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00333545 | 14924 | d8265b9ec1f8cd9eec0d78cf98cb6ab2 |
| nfe-0077 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00668970 | 32630 | 20567e1ec1b3aba4e8d36de52c6c4b67 |
| nfe-0079 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00647370 | 33772 | 471beda56f8d8ffae744f1a339ea1ad1 |
| nfe-0084 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00711458 | 29676 | 8c40606d8d5c236e50ee6c8760b48b87 |
| nfe-0085 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00719820 | 30991 | fa3b004f70fdfe8d91f670f48f78902e |
| nfe-0088 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00688458 | 29269 | fcb08329580191ab9dc940f8bd482bbd |
| nfe-0091 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00228283 | 10744 | 06bb3cdb67e2d5d40024467d0dfa10a0 |
| nfe-0092 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00228983 | 10660 | 89ee87222f0018a943e613b78dc632b9 |
| nfe-0093 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00279833 | 14322 | 7abbe791fcdb6b2eab2874687979eb76 |
| nfe-0094 | success | 27/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00232133 | 10620 | b931a3c61e8a1c3688210f5308428c0a |
| nfe-0095 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00221533 | 10515 | d34e2914203f016f629d418c66f867e6 |
| nfe-0096 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00222833 | 9989 | e4db20a6ddc53835b888d01093989268 |
| nfe-0097 | validation_failed | 25/27 | 3 | 0/3 | 3E/1W | 0.00 | 0.00540235 | 31752 | 24049d1e3de8d32a0daf7cb13a55171c |
| nfe-0098 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00219183 | 9925 | 715b31ed55b3bbfbb2006568d790ab35 |
| nfe-0123 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00266583 | 13953 | 1bf59c2d8b0007caf8db7af81cebea71 |
| nfe-0124 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00342483 | 18857 | 245d702c5a7bc303305d1db56975cae4 |
| nfe-0125 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00486483 | 29362 | 762280d2d1ba8dcbbb6c8ff7f16a2e74 |
| nfe-0126 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00526304 | 31999 | 559904abda247c7b080692995b259980 |
| nfe-0127 | validation_failed | 27/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.00806255 | 47981 | 3fe330ed8d538c44172755ec609a8db3 |
| nfe-0128 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00302633 | 15501 | c376dfb0af08fa90eea286c10cf1d2ad |
| nfe-0129 | validation_failed | 25/27 | 3 | 0/3 | 2E/0W | 0.00 | 0.00994305 | 63886 | 9c40428cbcb05781c011e003c95c6f76 |
| nfe-0130 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00280383 | 13979 | 28b228af8bb429adb0ffab3255893e45 |
| nfe-0139 | validation_failed | 27/27 | 3 | 0/3 | 2E/0W | 0.00 | 0.01129335 | 57247 | ac110f6c278db2f6746506a2239a48ca |
| nfe-0140 | validation_failed | 26/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.01180755 | 60460 | 60669033b2ba088926afd3a26c5cb273 |
| nfe-0141 | validation_failed | 25/27 | 3 | 0/3 | 2E/0W | 0.00 | 0.01649035 | 95093 | 8c2b7b53fdff48de7625590dfda115c9 |
| nfe-0142 | success | 25/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00457433 | 23984 | 6af4f6dfbe7f1875a2d4a487c497cf09 |
| nfe-0143 | validation_failed | 25/27 | 3 | 0/3 | 5E/0W | 0.00 | 0.01143755 | 61467 | fe60ffbf5226199137f2dab06e1c0994 |
| nfe-0144 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00783634 | 38843 | 53eb9833c8f0e1920c51b8fc90ca6cf9 |
| nfe-0145 | validation_failed | 26/27 | 3 | 0/3 | 17E/0W | 0.00 | 0.01348535 | 102817 | 5561b867a5f3c1bc70a456b66ee61304 |
| nfe-0146 | validation_failed | 27/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.01192885 | 59913 | f5ee5b3ba8951f3d9c394910cd11c821 |
