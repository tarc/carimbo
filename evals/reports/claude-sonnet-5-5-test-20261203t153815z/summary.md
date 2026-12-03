# Run 20261203T153815Z-a718f1

- models: claude-sonnet-5-5
- cases: 100 (success 97, validation_failed 3)
- cost: US$0.45110010 incurred, US$6.49530400 notional, 0 unpriced (notional)
- cache: 133/141 answered attempts from the cache
- tokens in/out: 290177/365919
- model latency: p50 13735 ms, p95 40553 ms (original latency, also on a replay)
- validation_failed (caught): 3
- grader: grader-003, tolerance 0.00

## Correct invoices

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| test text (primary) | 60 | 60 | 0 | 60 | 1.0000 | [0.9398, 1.0000] |
| test image | 40 | 5 | 0 | 23 | 0.5750 | [0.2149, 0.8699] |
| test pooled | 100 | 60 | 0 | 83 | 0.8300 | [0.7159, 0.9044] |

supplementary, not a primary metric: test image_without_recipient_name 33/40 correct (5 invoices, 0 excluded), rate 0.8250, 95% interval [0.3963, 0.9713]

- test text: 31 of 60 cases carry a DANFE wrap hazard (see D-47)

## Rendering

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| test rendering=text | 60 | 60 | 0 | 60 | 1.0000 | [0.9398, 1.0000] |
| test rendering=image_clean | 5 | 5 | 0 | 4 | 0.8000 | [0.3755, 0.9638] |
| test rendering=barcode_damaged | 5 | 5 | 0 | 4 | 0.8000 | [0.3755, 0.9638] |
| test rendering=rotation/mild | 5 | 5 | 0 | 4 | 0.8000 | [0.3755, 0.9638] |
| test rendering=rotation/severe | 5 | 5 | 0 | 2 | 0.4000 | [0.1176, 0.7693] |
| test rendering=blur/mild | 5 | 5 | 0 | 4 | 0.8000 | [0.3755, 0.9638] |
| test rendering=blur/severe | 5 | 5 | 0 | 2 | 0.4000 | [0.1176, 0.7693] |
| test rendering=low_dpi/mild | 5 | 5 | 0 | 3 | 0.6000 | [0.2307, 0.8824] |
| test rendering=low_dpi/severe | 5 | 5 | 0 | 0 | 0.0000 | [0.0000, 0.4345] |

## Items

| scope | true rows | predicted rows | matched | precision | recall | F1 | all values correct |
|---|---|---|---|---|---|---|---|
| overall | 1561 | 1561 | 1561 | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 0.9859 [0.9743, 0.9966] |
| test | 1561 | 1561 | 1561 | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 0.9859 [0.9743, 0.9966] |

## Silent errors

| scope | success cases | invoices | silent | rate | 95% interval | payment | other |
|---|---|---|---|---|---|---|---|
| overall | 97 | 60 | 14 | 0.1443 | [0.0769, 0.2546] | 0 | 14 |
| test | 97 | 60 | 14 | 0.1443 | [0.0769, 0.2546] | 0 | 14 |

## Key source

- overall: barcode_agreed 63 of 67, barcode_corrected 7 of 8, model_fallback 13 of 25
- test: barcode_agreed 63 of 67, barcode_corrected 7 of 8, model_fallback 13 of 25

## Repair effect

First pass is what repair budget 0 yields on the same first answers, not an independent repair-0 run (D-66).

- overall: first pass 68 of 100 correct, final 83 of 100, 15 fixed, 4 damaged of 29 repaired
- test: first pass 68 of 100 correct, final 83 of 100, 15 fixed, 4 damaged of 29 repaired

## Failure tags

| tag | values | cases |
|---|---|---|
| value_from_other_row | 1 | 1 |
| value_from_other_box | 4 | 1 |
| digit_substitution | 22 | 6 |
| digit_count | 1 | 1 |
| text_near_miss | 11 | 10 |
| text_wrong | 6 | 6 |
| untagged | 16 | 3 |

61 wrong values, 16 untagged, tag list failure-tags-1

## Cases

| case_id | status | fields | attempts | hits | findings | total delta | cost | latency ms | trace id |
|---|---|---|---|---|---|---|---|---|---|
| nfe-0003 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02945650 | 217 | 6184505a762e57dff5f2e403a3a8e1ef |
| nfe-0005 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03008900 | 217 | 61ae41a05a84cb854f1d65df8aa7bbf0 |
| nfe-0006 | success | 27/27 | 1 | 1/1 | 0E/3W | 0.00 | 0.04099650 | 97 | ff0b3fbbfa830d5d657f24af44e2b7b7 |
| nfe-0008 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03035650 | 96 | ed91ec01536568fd055170da9aa62a51 |
| nfe-0009 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03343150 | 79 | 9135fcfc0b2b35dee13cd590a77bed58 |
| nfe-0010 | success | 27/27 | 1 | 1/1 | 0E/2W | 0.00 | 0.03240400 | 90 | 097028be5331984bbea38261ac21ef72 |
| nfe-0012 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03839150 | 87 | 573ae11238cb2004cba7b0ae994bb1c3 |
| nfe-0013 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02703650 | 75 | 0a2e45655a5c872beadb3f877b7064ff |
| nfe-0014 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03243650 | 79 | b4ff21c2b9f64d7e6b7a85ffb70b6726 |
| nfe-0015 | success | 27/27 | 1 | 1/1 | 0E/7W | 0.00 | 0.06026150 | 91 | 713c63ba9b2f4f6dce8413901261abc6 |
| nfe-0016 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.05889650 | 102 | 5a3b658d4b19d343e38608c75e15ce8f |
| nfe-0018 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.06698400 | 88 | bac2399131ab7f7c62f63c349e68f344 |
| nfe-0019 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04435150 | 81 | 68570b523fa095541784d6d08c9685f5 |
| nfe-0020 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04164900 | 89 | afbbd81924ba53099fb319c663814b6b |
| nfe-0021 | success | 27/27 | 1 | 1/1 | 0E/2W | 0.00 | 0.04033400 | 73 | ca05b0751dfbce4cc9c855e6ae9337fe |
| nfe-0022 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.05401150 | 86 | c4880749baddf42e1fe3b769f6218892 |
| nfe-0025 | success | 27/27 | 1 | 1/1 | 0E/12W | 0.00 | 0.05665650 | 77 | 3e42291b7c218947190cacbb06d6f451 |
| nfe-0028 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.05562150 | 70 | 829a33abb183e44eca2662494efe02ef |
| nfe-0030 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.06866900 | 90 | d2e7a082939d868583a2da7effbc79b4 |
| nfe-0031 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.09210400 | 98 | 376e177bdfaee4a4d6de898a40039ccc |
| nfe-0032 | success | 27/27 | 1 | 1/1 | 0E/9W | 0.00 | 0.08249650 | 87 | 184f883719d7c656d27cde43b58c62cb |
| nfe-0034 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.09033150 | 85 | 0faaa4f5eabde64be3ecb6d6648784c0 |
| nfe-0035 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.07803400 | 93 | bf0f5e5a0572f01fcf04b5dba5de192f |
| nfe-0036 | success | 27/27 | 2 | 2/2 | 0E/54W | 0.00 | 0.30406900 | 100 | 3eb9b8177e634b7920b560f37296251c |
| nfe-0039 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.10315150 | 88 | 7ba1e49c54818d841095077a549fc62d |
| nfe-0040 | success | 27/27 | 1 | 1/1 | 0E/11W | 0.00 | 0.10336150 | 80 | 4dbceeff4cc8811e8f438639fbb536cb |
| nfe-0041 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.19934780 | 83 | 34686009903056e140d53be628d96b79 |
| nfe-0043 | success | 27/27 | 1 | 1/1 | 0E/17W | 0.00 | 0.10191900 | 78 | 760a35e410712b7f6f8e9661d0b1e050 |
| nfe-0044 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.10396650 | 90 | 244cd1d60367f68f775922f703b7e5af |
| nfe-0045 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.14013150 | 88 | b1c74f7e785ec503cd77d4c0019cd222 |
| nfe-0046 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03102400 | 82 | 9b607804f15c4455309e0477d926cb95 |
| nfe-0049 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02665150 | 65 | fc9559eee2a24b8a874e6fa2223eaffe |
| nfe-0050 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02830900 | 80 | 5c1893de5fde14a19656b31b6326b517 |
| nfe-0051 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03307150 | 80 | 87e1b4961501e41d78058a42ef00063e |
| nfe-0052 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04301650 | 81 | eb5b5a2c8d544a79c5dd95cc2d14ea70 |
| nfe-0054 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02809900 | 76 | 4908b640e34616d330b4e80242ef8ea6 |
| nfe-0055 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03302150 | 75 | 8dcd38ae9255237548f6c906075c759f |
| nfe-0056 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03255150 | 81 | 52f87510b9dfe4f649937c2e27eb0f0a |
| nfe-0058 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02926150 | 81 | f62deb81ba2909396e56b40dde2b39fe |
| nfe-0062 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04165650 | 81 | ba4e5de0c1a10b042336f5919b478b42 |
| nfe-0063 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.06780400 | 91 | 4e29d72f378950119e7316442e050173 |
| nfe-0065 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04133900 | 91 | 1cf276eac003bd47634425dc6fb8075f |
| nfe-0066 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04763400 | 80 | 88564397b1290f5be392ee19a6205c3b |
| nfe-0068 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.06206650 | 87 | 457edfdf7a42c383874b6753389048d1 |
| nfe-0069 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.06231650 | 88 | 4c5b69d2135e5605c76292df382ffbbf |
| nfe-0070 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.05349650 | 85 | 1a61529976f37826a05f1b0c932e14e7 |
| nfe-0072 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04848650 | 70 | 84fdf8d759ff10d4b2faffcb04499c85 |
| nfe-0073 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04661900 | 83 | 924695cb1834435c1422ae155f31ebc5 |
| nfe-0074 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.08839900 | 102 | 26185f87bd14d9eaaa624089fafb6167 |
| nfe-0075 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.06952400 | 80 | 23c0a75fb51778d0a7a90f9d4f956894 |
| nfe-0076 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.09164900 | 88 | 14715579fc349ce6dca0dfa9f9d75ff5 |
| nfe-0078 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.07118650 | 99 | 6c8bda1d57e6289d6ca6bcca6b671ea6 |
| nfe-0080 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.08675650 | 83 | 27bcb799c3583fe42de1f96a0ccc4f93 |
| nfe-0081 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.12999150 | 100 | 36ac774d41198b8bcd9f123d2c6aff51 |
| nfe-0082 | success | 27/27 | 2 | 1/2 | 0E/0W | 0.00 | 0.16336900 | 42767 | 9ebc5f2ec03583785a2e65aa1022db0d |
| nfe-0083 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.16483900 | 88 | 17a41a3f16058d9bf6a171cfc624918f |
| nfe-0086 | success | 27/27 | 2 | 1/2 | 0E/0W | 0.00 | 0.14199400 | 32232 | 1e46f5e498133391b98defe49f242048 |
| nfe-0087 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.10375650 | 74 | bfdb4bfe0b37cc94d5f4d68a3f61e742 |
| nfe-0089 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.10402900 | 79 | 5e55509d908ea41b473b75243bc1c1b6 |
| nfe-0090 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.11587150 | 86 | cdd13bbb986bebfe2cab7255d472b28a |
| nfe-0099 | success | 26/27 | 3 | 1/3 | 0E/0W | 0.00 | 0.07406710 | 15660 | 49b7994ad18ea3aa548385d044a5ea64 |
| nfe-0100 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02477650 | 98 | 456db69933222fc33b003b96a2584ae2 |
| nfe-0101 | success | 27/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.07483670 | 245 | 641b16f23f45a36c169a1771cbbbe0ba |
| nfe-0102 | success | 27/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.06338470 | 252 | 3be20be915e0710f3dfeec3f7c0af92b |
| nfe-0103 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.04385260 | 240 | 59823c02b290280fb8a3ecd47fa00ff2 |
| nfe-0104 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.04320460 | 234 | cc2c17631ff542854935f0d15bbda0a5 |
| nfe-0105 | success | 26/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.05471070 | 215 | 7e3b79212f7e97f6f54b6fd6ee5ab49d |
| nfe-0106 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.04406260 | 248 | b6a8e9dc7076f393bace78d10b04ecf6 |
| nfe-0107 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03812650 | 91 | 4392ae9579f8999cf8ee88cd34f4c210 |
| nfe-0108 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03812650 | 84 | e5d8d3da7b541b942cbb464e5ba3969b |
| nfe-0109 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03812650 | 91 | 3e2767461eb6d40caf0b67c779f21f2e |
| nfe-0110 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03812650 | 243 | 1ebdfbf3ccc4606e8ba52a468f9d5546 |
| nfe-0111 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03812650 | 243 | 1d94707e0ce34b9575af54ce327b5850 |
| nfe-0112 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03812650 | 229 | 09dadddc3b3206d9a54bfa400cc2ce10 |
| nfe-0113 | validation_failed | 26/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.10869470 | 216 | 83b91d630dc20c906a3c9b4ee3064ce6 |
| nfe-0114 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03812650 | 254 | 0e1fedeeeed132edcaf4f2677e21d7bf |
| nfe-0115 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.06512660 | 87 | b1899da8a49329d0c518eb796640f594 |
| nfe-0116 | success | 27/27 | 2 | 1/2 | 0E/0W | 0.00 | 0.08240300 | 14634 | 545467a11647087611dcfbe240c2b7d5 |
| nfe-0117 | success | 26/27 | 2 | 1/2 | 0E/0W | 0.00 | 0.07127900 | 18263 | e0d4a695e4e8f54bfc13d3c9acf6ba58 |
| nfe-0118 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.06671260 | 236 | a7ea8336fda85c2afcf40913be1bb1bd |
| nfe-0119 | success | 27/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.09649070 | 240 | 1b45bd419e946ca75752991d27df8893 |
| nfe-0120 | success | 27/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.07803270 | 227 | 3b13fd26879329ded422c62b5ca89f45 |
| nfe-0121 | validation_failed | 25/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.09861470 | 218 | 5b614f734bae2bc2a6196012c88efd17 |
| nfe-0122 | success | 27/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.10040470 | 252 | f7806b3823cd91192993002f191ad766 |
| nfe-0131 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02240650 | 83 | 695f3ff75e22477c8542fd0ad149115e |
| nfe-0132 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02240650 | 81 | e4d56e50484b50eabfee85ededee8fae |
| nfe-0133 | success | 26/27 | 2 | 1/2 | 0E/0W | 0.00 | 0.05368100 | 9399 | 27c3ff4d9f6c565d5ffa8795807688f8 |
| nfe-0134 | success | 26/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.04920470 | 239 | a2dfabce7531c3bafd6e685a23c656c4 |
| nfe-0135 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.03655860 | 237 | d5df6480095c4b158a128db055eb278d |
| nfe-0136 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.03807060 | 221 | da2bab36650a637498cdccf6821b3af2 |
| nfe-0137 | success | 26/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.04822870 | 208 | 7f4d8910fb196ca588f5c1991d7c28e2 |
| nfe-0138 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.03634060 | 233 | 3a60086128e584ec598d8f775e0f7345 |
| nfe-0147 | success | 27/27 | 2 | 1/2 | 0E/0W | 0.00 | 0.06844500 | 16342 | 548adecc13815320c27906c59a15d43b |
| nfe-0148 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03540650 | 83 | ef6c33b2d88aad2f76acd13e17b423ed |
| nfe-0149 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03517650 | 251 | 9896fdbf47edc15d17b3cd18223089a1 |
| nfe-0150 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03541650 | 248 | 81f35c15ba32659191df46675de29510 |
| nfe-0151 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03540650 | 253 | 17528abea041ced3fc715aa00b457aa6 |
| nfe-0152 | success | 27/27 | 2 | 2/2 | 0E/1W | 0.00 | 0.06623260 | 226 | ae2ecdca486e484f5195d6a67c0afa1e |
| nfe-0153 | validation_failed | 24/27 | 3 | 3/3 | 1E/0W | 85.73 | 0.09064070 | 210 | f298c32aaf44489fd2934cdb340487b6 |
| nfe-0154 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03540650 | 240 | 9c8236160073dee59622342dbca36dda |
