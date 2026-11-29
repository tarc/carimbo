# Run 20261129T181300Z-4d9cfd

- models: claude-sonnet-5-5
- cases: 100 (success 97, validation_failed 3)
- cost: US$5.12896090 incurred, US$6.63483650 notional, 0 unpriced (notional)
- cache: 27/150 answered attempts from the cache
- tokens in/out: 323043/385993
- model latency: p50 15441 ms, p95 43171 ms (original latency, also on a replay)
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
| nfe-0003 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02945650 | 45 | bc1dc359ac8e026e056b137a4e511d8f |
| nfe-0005 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03008900 | 45 | e10167c579ff48c02aa44bfaf2f51b28 |
| nfe-0006 | success | 27/27 | 1 | 1/1 | 0E/3W | 0.00 | 0.04099650 | 8 | 2cb20a428cab2c5e88c4efd5ef15a307 |
| nfe-0008 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03035650 | 7 | 21106a5e4a179f83dc356cb89a432dcc |
| nfe-0009 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.05430980 | 5 | 09c4bc040f7cf1d2ff1658c2927a660a |
| nfe-0010 | success | 27/27 | 1 | 1/1 | 0E/2W | 0.00 | 0.03240400 | 1 | 87c49ae94a0481e6c9b31d9b025145a8 |
| nfe-0012 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03839150 | 2 | 70511893052c5f00e8c8e77c7b74b218 |
| nfe-0013 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.02703650 | 1 | d708d64427a14e45e1531883ebb1f0eb |
| nfe-0014 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.03243650 | 1 | afb936a86bc4714062eb57bbc3760d13 |
| nfe-0015 | success | 27/27 | 1 | 1/1 | 0E/7W | 0.00 | 0.06026150 | 4 | c97f93cd2e48d83d71529f2d86dbbea5 |
| nfe-0016 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.05889650 | 4 | d5ed6fd649edd1df491feaa9b7e18514 |
| nfe-0018 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.06698400 | 7 | c2ac0d80c3d1f87539d0387614eebdca |
| nfe-0019 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04435150 | 4 | 14dff606a04774707f1c16bd88412c51 |
| nfe-0020 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.04164900 | 2 | dc87159f4ec0bd095a574fef3efb4a91 |
| nfe-0021 | success | 27/27 | 1 | 1/1 | 0E/2W | 0.00 | 0.04033400 | 2 | b8779082e0db3c11f729b6edfd4554da |
| nfe-0022 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.05401150 | 4 | 8125f7bc84e812ab99476603ed48105a |
| nfe-0025 | success | 27/27 | 1 | 1/1 | 0E/12W | 0.00 | 0.05665650 | 4 | 0ec3d1a71833b3a2c02816fb31558613 |
| nfe-0028 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.05562150 | 3 | d957eec2f6bd9c35cf796f0f7962b90b |
| nfe-0030 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.12688880 | 16 | aff0139f540675bb0b149192f574fb21 |
| nfe-0031 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.09210400 | 13 | 707bfb1837e670b44a2f8a2d064b27c4 |
| nfe-0032 | success | 27/27 | 1 | 1/1 | 0E/9W | 0.00 | 0.08249650 | 7 | 0c986675e34f5bf0c9ae6c5c287b7945 |
| nfe-0034 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.09033150 | 6 | 327f11423affacd64565bb7bbab35bb3 |
| nfe-0035 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.07803400 | 6 | 370f706cf5d77156fb6a188e3c8b7497 |
| nfe-0036 | success | 27/27 | 2 | 1/2 | 0E/54W | 0.00 | 0.30406900 | 48748 | df865fe482c75f744c059bdecabac1e2 |
| nfe-0039 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.10315150 | 6 | 3e9ada0143e870a597c55d10548229c6 |
| nfe-0040 | success | 27/27 | 1 | 0/1 | 0E/11W | 0.00 | 0.10336150 | 31723 | e73346cc3366b44b615d31b37f339d49 |
| nfe-0041 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.19934780 | 63145 | ccfb306bb6a85dc07b332ff31575fcb8 |
| nfe-0043 | success | 27/27 | 1 | 0/1 | 0E/17W | 0.00 | 0.10191900 | 30390 | a70ff4c84bd45e4fa262a309f989c2b9 |
| nfe-0044 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.10396650 | 31331 | ae5f848ef52e887f9b38f685667bf963 |
| nfe-0045 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.14013150 | 46850 | 93a074bc10c7d932cf2c6a7bd7eb5afe |
| nfe-0046 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03102400 | 5373 | c887e248937b46c4fbaf7c2e918adb9a |
| nfe-0049 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.02665150 | 3524 | b96c1325749d1bf311940866faab0075 |
| nfe-0050 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.02830900 | 4129 | 49f5e920958f774661f8e447fa96ddc9 |
| nfe-0051 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03307150 | 6243 | d2132bb0c0cc30d2b660de074ba7cbed |
| nfe-0052 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.07393020 | 20597 | 20a0c5c93e59cb2324f36af6349aad72 |
| nfe-0054 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.04697440 | 14249 | 1865514c769e0229c15f117b34fa5c92 |
| nfe-0055 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03302150 | 6035 | 0bfca6103ceb9677c96c69c4bbaad7f5 |
| nfe-0056 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03255150 | 5812 | c5140e7a506295db54fdb57942eefaf4 |
| nfe-0058 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.02926150 | 4526 | 6666a7fd0ad9979694a35e799e703ca4 |
| nfe-0062 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.04165650 | 9075 | 1fe046a51947b5efc04f4b2ff9bb8040 |
| nfe-0063 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.06780400 | 18812 | f61fac2642191ea94af3d937e64521c2 |
| nfe-0065 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.04133900 | 9413 | 7ec14dc54d387e98244fc7571521a60d |
| nfe-0066 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.04763400 | 11291 | 0e4fdf2d0f480a3a4e395d43b056006a |
| nfe-0068 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.06206650 | 17598 | 17665dfdebac3305f1b6cf800d0b3d4f |
| nfe-0069 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.06231650 | 16937 | 58a3760196f693ae1aea05643cf72921 |
| nfe-0070 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.05349650 | 13656 | f06d28273f13fe3a9e4cff5eb2f98a60 |
| nfe-0072 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.04848650 | 12269 | b5954c5ffb11bc6dbaff2e8ea9769976 |
| nfe-0073 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.04661900 | 11435 | 8a05be436604fc6e98cb61e97c4118a0 |
| nfe-0074 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.08839900 | 28357 | 54c2a3ee17d793778531e499a6fb86f9 |
| nfe-0075 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.06952400 | 20046 | 8d9eb21b70bb2eb18eaf81de8e9c67a7 |
| nfe-0076 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.09164900 | 27861 | 9209680ef92c7b5068efbe780616fa79 |
| nfe-0078 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.13379540 | 43181 | ebc85819679a5d0987f83a5e08c5ceac |
| nfe-0080 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.08675650 | 25680 | a457e27575ee1666fc85783cc4010779 |
| nfe-0081 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.12999150 | 40560 | 7b650067e2f1e907f062f332671408fa |
| nfe-0082 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.13091380 | 44892 | 110679f6f39ac6ce7cde683567cca1ef |
| nfe-0083 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.16483900 | 56711 | b23bb16430f805cee6a86d6f5b381225 |
| nfe-0086 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.11004720 | 34188 | 2101f40d2e2053b11a7f42239d1a952e |
| nfe-0087 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.10375650 | 31012 | cc035cd0826c14d71bfd26720966b1df |
| nfe-0089 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.10402900 | 29686 | 8d34ec208e43df7478a08fa322085826 |
| nfe-0090 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.11587150 | 35130 | 4fef541e91eea5f88192630ffe13b3e2 |
| nfe-0099 | success | 26/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.06817870 | 25569 | 95d6d6c339a5f70ac70aa07b559ad371 |
| nfe-0100 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.04741860 | 15475 | 7c245182ce59a02ecaaecb734fe285c8 |
| nfe-0101 | success | 27/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.07483670 | 30730 | a84318af2b181e3ccc2fa1749d3da9f2 |
| nfe-0102 | success | 27/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.06338470 | 20615 | af779e002ae4f907e3f09f4e024ee278 |
| nfe-0103 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.04385260 | 13371 | b26ccb50d49c2be99ba51f8718d805a9 |
| nfe-0104 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.04320460 | 13497 | 9992b8e1e88734e9dadb7db7a7546f36 |
| nfe-0105 | success | 26/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.05471070 | 17822 | 82d7490a9b9e957b3d3edfd8a6865044 |
| nfe-0106 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.04406260 | 13272 | c85092482db2b56578fbb9334ca39d4d |
| nfe-0107 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03812650 | 10875 | f2006e5a0c615cccc42db84b9e8853e8 |
| nfe-0108 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03812650 | 10525 | 0105c0d9c28b6b0992089156dff2f565 |
| nfe-0109 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03812650 | 10864 | f078f39c0cd2007fe87c040d890a895e |
| nfe-0110 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03812650 | 10751 | 161af44d537cbe85f6849b095c25ed58 |
| nfe-0111 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03812650 | 10775 | ac592782499b916d56057a72b7e611c9 |
| nfe-0112 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03812650 | 10187 | 9aad5e85f4c708c16e787d37d807e2b5 |
| nfe-0113 | validation_failed | 26/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.10869470 | 36978 | e185fc0edf449a0ae1bbd752aa5cdce5 |
| nfe-0114 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03812650 | 10321 | fa11895a386a198d09f33c923d82f718 |
| nfe-0115 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.06512660 | 21330 | adc53961510aa62bf8e53f8efa9e76fa |
| nfe-0116 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.06933260 | 22908 | 9668494fb2935ce1eba1c82f678e20c6 |
| nfe-0117 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.05711860 | 19404 | 745e3a39c56c70045d38ca6a7e232188 |
| nfe-0118 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.06671260 | 21273 | d9ce3cfa3dfdcf52bfba124ac64b8ebf |
| nfe-0119 | success | 27/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.09649070 | 29628 | ea55db73c5b3b5b5a0dbf5f75f532f70 |
| nfe-0120 | success | 27/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.07803270 | 25380 | 3745f871d9dd57f9e3eaae523f8618f6 |
| nfe-0121 | validation_failed | 25/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.09861470 | 32851 | a4fb4284068c6f157e2c266d4f2e9906 |
| nfe-0122 | success | 27/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.10040470 | 32666 | b3123d8046848088385acc14270669ea |
| nfe-0131 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.03601060 | 9170 | 0d4bc66b50142bea9914e04b17539bf0 |
| nfe-0132 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.03644460 | 9585 | 7ac1e9caf2ff6b769df9b4f5f697f045 |
| nfe-0133 | success | 26/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.06237470 | 23942 | ead012b020e41a87db9bb5f15993029d |
| nfe-0134 | success | 26/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.04920470 | 17570 | 3aea10fd0c502e66d9e5326ab4365ed1 |
| nfe-0135 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.03655860 | 9040 | bf2bfe95d074043baa8d1346f18df0fc |
| nfe-0136 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.03807060 | 11369 | 8bbb2637cfe8e96b91e9de4f0f6f83fa |
| nfe-0137 | success | 26/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.04822870 | 13749 | 24264af141c0e22f4946b1b655e02e35 |
| nfe-0138 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.03634060 | 9441 | 7837ec64151814478acb8e95f4a203b3 |
| nfe-0147 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.05502460 | 21357 | e33058bd540545274212b52f2b43b07c |
| nfe-0148 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03540650 | 9460 | 82387791a38f25268dce3d6c7e4e5303 |
| nfe-0149 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03517650 | 9379 | c02a2506306c7993d6c29e5bd40cbed2 |
| nfe-0150 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03541650 | 9454 | fe4c1d74b753841e4fec84975ed2037e |
| nfe-0151 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03540650 | 9478 | 31fbd086c2e59ef5d4af0d38680a6619 |
| nfe-0152 | success | 27/27 | 2 | 0/2 | 0E/1W | 0.00 | 0.06623260 | 21079 | b4da23c3f7e763b6d670ecbe588a141c |
| nfe-0153 | validation_failed | 24/27 | 3 | 0/3 | 1E/0W | 85.73 | 0.09064070 | 28337 | 0ec521ec0c78276e61eecdb76945577e |
| nfe-0154 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.03540650 | 9413 | 62cd917de9fc4c79462324d22f99d549 |
