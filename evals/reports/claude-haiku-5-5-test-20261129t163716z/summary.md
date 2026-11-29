# Run 20261129T163716Z-413775

- models: claude-haiku-5-5
- cases: 100 (success 89, validation_failed 11)
- cost: US$0.50004651 incurred, US$0.50004651 notional, 0 unpriced (notional)
- cache: 0/132 answered attempts from the cache
- tokens in/out: 299950/729697
- model latency: p50 19798 ms, p95 56220 ms (original latency, also on a replay)
- validation_failed (caught): 11
- grader: grader-003, tolerance 0.00

## Correct invoices

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| test text (primary) | 60 | 60 | 0 | 56 | 0.9333 | [0.8407, 0.9738] |
| test image | 40 | 5 | 0 | 6 | 0.1500 | [0.0219, 0.5823] |
| test pooled | 100 | 60 | 0 | 62 | 0.6200 | [0.4935, 0.7321] |

supplementary, not a primary metric: test image_without_recipient_name 18/40 correct (5 invoices, 0 excluded), rate 0.4500, 95% interval [0.1431, 0.8004]

- test text: 31 of 60 cases carry a DANFE wrap hazard (see D-47)

## Rendering

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| test rendering=text | 60 | 60 | 0 | 56 | 0.9333 | [0.8407, 0.9738] |
| test rendering=image_clean | 5 | 5 | 0 | 2 | 0.4000 | [0.1176, 0.7693] |
| test rendering=barcode_damaged | 5 | 5 | 0 | 0 | 0.0000 | [0.0000, 0.4345] |
| test rendering=rotation/mild | 5 | 5 | 0 | 2 | 0.4000 | [0.1176, 0.7693] |
| test rendering=rotation/severe | 5 | 5 | 0 | 0 | 0.0000 | [0.0000, 0.4345] |
| test rendering=blur/mild | 5 | 5 | 0 | 1 | 0.2000 | [0.0362, 0.6245] |
| test rendering=blur/severe | 5 | 5 | 0 | 0 | 0.0000 | [0.0000, 0.4345] |
| test rendering=low_dpi/mild | 5 | 5 | 0 | 1 | 0.2000 | [0.0362, 0.6245] |
| test rendering=low_dpi/severe | 5 | 5 | 0 | 0 | 0.0000 | [0.0000, 0.4345] |

## Items

| scope | true rows | predicted rows | matched | precision | recall | F1 | all values correct |
|---|---|---|---|---|---|---|---|
| overall | 1561 | 1561 | 1560 | 0.9994 [0.9980, 1.0000] | 0.9994 [0.9980, 1.0000] | 0.9994 [0.9980, 1.0000] | 0.9513 [0.9078, 0.9940] |
| test | 1561 | 1561 | 1560 | 0.9994 [0.9980, 1.0000] | 0.9994 [0.9980, 1.0000] | 0.9994 [0.9980, 1.0000] | 0.9513 [0.9078, 0.9940] |

## Silent errors

| scope | success cases | invoices | silent | rate | 95% interval | payment | other |
|---|---|---|---|---|---|---|---|
| overall | 89 | 59 | 27 | 0.3034 | [0.2011, 0.4297] | 1 | 26 |
| test | 89 | 59 | 27 | 0.3034 | [0.2011, 0.4297] | 1 | 26 |

## Failure tags

| tag | values | cases |
|---|---|---|
| dropped_row | 1 | 1 |
| invented_row | 1 | 1 |
| digit_transposition | 5 | 5 |
| digit_substitution | 89 | 19 |
| digit_count | 1 | 1 |
| text_near_miss | 18 | 16 |
| text_wrong | 16 | 15 |
| tax_code_wrong | 8 | 4 |
| untagged | 17 | 8 |

156 wrong values, 17 untagged, tag list failure-tags-1

## Cases

| case_id | status | fields | attempts | hits | findings | total delta | cost | latency ms | trace id |
|---|---|---|---|---|---|---|---|---|---|
| nfe-0003 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00246133 | 10665 | 7f77b1e934b48412787fddc138396fd1 |
| nfe-0005 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00380507 | 19243 | 1117577ef8bcc3a8927ceae4eaabcfc2 |
| nfe-0006 | success | 27/27 | 1 | 0/1 | 0E/3W | 0.00 | 0.00304483 | 11651 | 3f38c6daee3c12052526446b1bccb1ca |
| nfe-0008 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00229783 | 8715 | f01d39eb22e26b8704698d8343af4476 |
| nfe-0009 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00282108 | 13274 | cd57ed9a0f2fa88440ed34ee0d158811 |
| nfe-0010 | success | 27/27 | 1 | 0/1 | 0E/2W | 0.00 | 0.00237970 | 9259 | 35c8ba03578deff245c8545b6708ad71 |
| nfe-0012 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00312658 | 13374 | e0e087fd30ee009b72b0a28255dc652c |
| nfe-0013 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00189433 | 6508 | 53e6aff720e86584f8f4a32e42c27531 |
| nfe-0014 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00236583 | 9399 | 096fd0ca80f2ff00845968a24e51cbd5 |
| nfe-0015 | success | 27/27 | 1 | 0/1 | 0E/7W | 0.00 | 0.00459758 | 20672 | 4fa475467ddda75d5a31b13333dc81e1 |
| nfe-0016 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00481933 | 21807 | bb9e49390d60b94a7b08158441295693 |
| nfe-0018 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00513720 | 22758 | 83e5444871329a7cb86660dd130c01ce |
| nfe-0019 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00294608 | 11085 | 2566adfa47293eb88e7624eb2b1b3c98 |
| nfe-0020 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00309245 | 12970 | 71e6813f9bd88f70033446dc5f29152d |
| nfe-0021 | success | 27/27 | 1 | 0/1 | 0E/2W | 0.00 | 0.00294020 | 12487 | e2436be9181a94e9f2ac596d013a9ab9 |
| nfe-0022 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00421208 | 19012 | 6b25dc804ae687270a3d855dad73757a |
| nfe-0025 | success | 27/27 | 1 | 0/1 | 0E/12W | 0.00 | 0.00543833 | 29636 | d66fd0362d808780937698367a8b872f |
| nfe-0028 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00403058 | 17018 | 4111efdbac9f35749108dd58d2894b1f |
| nfe-0030 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00494845 | 22485 | c25155392856d78826d33164db73003f |
| nfe-0031 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00672320 | 31353 | 68fcbc302f6f32b0897a617e7cf927c4 |
| nfe-0032 | success | 27/27 | 1 | 0/1 | 0E/9W | 0.00 | 0.00723333 | 36340 | f1f8bbe60dfed3f26bffe4d77d173a33 |
| nfe-0034 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00608358 | 27585 | c2a238fa0c9f912d95b870f330a3a256 |
| nfe-0035 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00534270 | 23432 | 90077bc9e1b11d1d2fd7d9ab09948049 |
| nfe-0036 | success | 27/27 | 1 | 0/1 | 0E/54W | 0.00 | 0.01149883 | 56231 | 4a25315bc774c980d4041c623268eeab |
| nfe-0039 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00743658 | 32015 | 889e0c10b9b67a79f9015a24751cc839 |
| nfe-0040 | success | 27/27 | 1 | 0/1 | 0E/11W | 0.00 | 0.00797308 | 35775 | bbad7260f43ea0ec0b96591fc014b876 |
| nfe-0041 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00666233 | 28618 | f529f5feb7624c49a25feb8da2e903b7 |
| nfe-0043 | success | 27/27 | 1 | 0/1 | 0E/17W | 0.00 | 0.00754345 | 32132 | d8f985b95bc8b39c540d0040483cbff1 |
| nfe-0044 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00765233 | 32914 | 70939bfc3d86166299c9520a116b5cf9 |
| nfe-0045 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.02127587 | 116619 | 9f18092a5818000f0cbc18617ea0cd21 |
| nfe-0046 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00215470 | 7586 | 4577b8afd46342f11f6bdd40a69c4167 |
| nfe-0049 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00191358 | 6631 | 8b4cb7f55099b0ed546e35acad39362c |
| nfe-0050 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00199895 | 8413 | c2183abf47433a63150cfd075f046cb0 |
| nfe-0051 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00223108 | 7757 | 6adbf956f7cd086c2d55938ce6d1b598 |
| nfe-0052 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00317383 | 12510 | 48c59ada3b617099f8e8b47a9e5027f0 |
| nfe-0054 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00209045 | 7300 | 24ff37a73c435b2a0001ea5f7388ea8d |
| nfe-0055 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00405351 | 19550 | 5ec52e81cc47be05026fd0cc586a04fb |
| nfe-0056 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00267458 | 11433 | 557331f3b7304b5c0230e6d7717e5aa8 |
| nfe-0058 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00229508 | 8914 | 405f4f04a29362d325d2b77fced21046 |
| nfe-0062 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00315633 | 13000 | 97354ef2c5bcbf147464453cb9ec0ed1 |
| nfe-0063 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00467170 | 20382 | 9dcafd3c07137d9b48bf744db223ab45 |
| nfe-0065 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00288145 | 11279 | a51f5cf421fb4aa98e5eb287a71526a2 |
| nfe-0066 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00324170 | 13341 | 138920e1e7ac0c6cebfe9013b9417f7a |
| nfe-0068 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00451933 | 20695 | 496f47089028ae2b170af93539a16203 |
| nfe-0069 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00451033 | 20226 | c3e65c7b3225a11efaf3e6d2e576958f |
| nfe-0070 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00351533 | 13913 | 258f4f9becd86cd54f8b0815bc018cc3 |
| nfe-0072 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00351783 | 15326 | 3f1ae615c67faf6d0ca2e705fde4c68e |
| nfe-0073 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00325395 | 13137 | 4777f6c00c098097dde9945e484bedd3 |
| nfe-0074 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00626145 | 29717 | f8e0c61393402b2964c268f037beab04 |
| nfe-0075 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00479720 | 21335 | d3952fcea2cd20670190eaef0f3a27af |
| nfe-0076 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00621545 | 27515 | 92ba9e1bf41ea8cb3d4992385fab6195 |
| nfe-0078 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00468683 | 19709 | 401ef623cf98d5002cdde1ea85cac5ae |
| nfe-0080 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00594333 | 25484 | 81ef500ef03eedc1bea759441f088c97 |
| nfe-0081 | validation_failed | 27/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.02367564 | 110763 | 87efeed077760e29d0d3ed5afb1cbfd2 |
| nfe-0082 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00844158 | 38393 | 79610bd374e594c4854549e1a336bc48 |
| nfe-0083 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.01090545 | 49889 | c8cedf7fad53cbd7ef2dc9f5d53d4cbf |
| nfe-0086 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00728670 | 35373 | 58a0ade7176bb0b392b602e8f402e140 |
| nfe-0087 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00742333 | 31619 | bc04536e773de34da670cd8771864769 |
| nfe-0089 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00658395 | 29407 | f5bf7255bc03897f6e718d14a43bb060 |
| nfe-0090 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00883858 | 43007 | 969e4bcae96f3543e5c578fd32bb1bd8 |
| nfe-0099 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00360983 | 20273 | bdc965fde716c17b4345948aa96d0169 |
| nfe-0100 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00479334 | 30780 | 8a7755bac2295ae5fec2f6a64700bc18 |
| nfe-0101 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00642004 | 42471 | 63659a788eab04db1bed3359b50a337b |
| nfe-0102 | validation_failed | 27/27 | 3 | 0/3 | 2E/0W | 0.00 | 0.00584975 | 40436 | 2744a6d123701f9726d473a38b46a6bc |
| nfe-0103 | success | 26/27 | 3 | 0/3 | 0E/0W | 0.00 | 0.00847025 | 58344 | 0d3ff365858667601b52d6c0a090d1e2 |
| nfe-0104 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00300033 | 16697 | 2300efd39f35bf3b180b9870f5b77f9f |
| nfe-0105 | validation_failed | 22/27 | 3 | 0/3 | 7E/0W | 0.00 | 0.00662335 | 42548 | 32359851b2a9db874b912afe44928a06 |
| nfe-0106 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00255133 | 15611 | dcb73adfb5b9b1966cb78c1a62da8c75 |
| nfe-0107 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00329783 | 16581 | dd70541f29b3c5a2f7395e3e1c0eaf78 |
| nfe-0108 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00343833 | 17030 | 2fc5a2a8a95f67c1db2926b34bf26b8c |
| nfe-0109 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00759683 | 52099 | 4763953937431a5c81f9d64573cb9da2 |
| nfe-0110 | validation_failed | 27/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.00675815 | 32246 | 00cff1816c8bd17c9040734ca080442b |
| nfe-0111 | validation_failed | 26/27 | 3 | 0/3 | 2E/0W | 0.00 | 0.00726725 | 36240 | 774520bcd76c82d2da5296b73e2bb37b |
| nfe-0112 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00280383 | 12555 | dabbf90e627e03f825b60c6c6dfcc7e1 |
| nfe-0113 | validation_failed | 24/27 | 3 | 0/3 | 10E/0W | 0.00 | 0.00985865 | 58127 | e31542ac1712efcbd77e3558c2b3bfed |
| nfe-0114 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00376983 | 19816 | c03a2efd03efa54ce792f870e783a4ce |
| nfe-0115 | success | 27/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00559994 | 33469 | 7c8e7b7ed77e19018bb1953b9509bdb9 |
| nfe-0116 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00523083 | 31959 | 83013e4a0c87e39f22d053cfb5b64da5 |
| nfe-0117 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00488383 | 28028 | 422714c64a239c06389ac7061e1a4261 |
| nfe-0118 | validation_failed | 27/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.00654415 | 32534 | e61c51c93d95c33c3a6048a692cb4648 |
| nfe-0119 | validation_failed | 27/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.00669015 | 34367 | ed09eae470deb157fef9b3236df71a93 |
| nfe-0120 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00272883 | 15160 | b440f3a36cdf64d8fbe4eae46821b1b1 |
| nfe-0121 | validation_failed | 26/27 | 3 | 0/3 | 7E/0W | 0.00 | 0.00856685 | 57266 | 8a892fdc8f95000062bb23280c160dea |
| nfe-0122 | validation_failed | 27/27 | 3 | 0/3 | 1E/0W | 0.00 | 0.00673915 | 34917 | c6744510ee7f97dfc4e7982d594e995d |
| nfe-0131 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00165683 | 6637 | 1e569a4399fa85904a0a1067b1aa3170 |
| nfe-0132 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00161783 | 5882 | de0487b3ac7b814415a83ebadf2b7431 |
| nfe-0133 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00354204 | 19096 | 3c98d673b88b1ce29fdaa8f95843fbc5 |
| nfe-0134 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00177983 | 8834 | 9254bfb097d2ffbfad52d816547207f2 |
| nfe-0135 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00169983 | 7058 | b4d69ca7d02e771ac8de2241fd969f8b |
| nfe-0136 | success | 25/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00173183 | 6481 | a76b3656b5bafc2a9c441807f1e87fb7 |
| nfe-0137 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00227333 | 12276 | b5d3c1b82d460a8a93638f2aec956024 |
| nfe-0138 | success | 26/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00173133 | 6892 | 08e8c93c4bb1125b31e5df3f707f31e5 |
| nfe-0147 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00269583 | 13141 | 2fc5feebc42ba96216401530ea88785c |
| nfe-0148 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00398333 | 22323 | e42ea6733679afa28138150d12060055 |
| nfe-0149 | success | 26/27 | 1 | 0/1 | 0E/1W | 0.00 | 0.00361483 | 19686 | e268820bf35be9f9dde3e4312f1672d8 |
| nfe-0150 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00292883 | 14540 | c95bf46856057e8573c884ae055b512f |
| nfe-0151 | success | 26/27 | 2 | 0/2 | 0E/0W | 0.00 | 0.00519534 | 33094 | 8662b4bce297f19baad2bfa0914ddfe6 |
| nfe-0152 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00291483 | 14162 | caff37dc9964e3986c7e63398fc9ea91 |
| nfe-0153 | validation_failed | 25/27 | 3 | 0/3 | 10E/1W | 0.00 | 0.00828735 | 51644 | 93b473f6eb86ecd340407120668bf515 |
| nfe-0154 | success | 27/27 | 1 | 0/1 | 0E/0W | 0.00 | 0.00260333 | 11201 | 06a7f07ee1e720c52e6b5fdd6f5b4979 |
