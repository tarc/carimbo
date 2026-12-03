# Run 20261203T151033Z-981b2f

- models: claude-haiku-5-5
- cases: 100 (success 90, validation_failed 10)
- cost: US$0.01543561 incurred, US$0.49751533 notional, 0 unpriced (notional)
- cache: 128/130 answered attempts from the cache
- tokens in/out: 293187/723047
- model latency: p50 19699 ms, p95 56220 ms (original latency, also on a replay)
- validation_failed (caught): 10
- grader: grader-003, tolerance 0.00

## Correct invoices

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| test text (primary) | 60 | 60 | 0 | 57 | 0.9500 | [0.8630, 0.9829] |
| test image | 40 | 5 | 0 | 6 | 0.1500 | [0.0219, 0.5823] |
| test pooled | 100 | 60 | 0 | 63 | 0.6300 | [0.5035, 0.7409] |

supplementary, not a primary metric: test image_without_recipient_name 18/40 correct (5 invoices, 0 excluded), rate 0.4500, 95% interval [0.1431, 0.8004]

- test text: 31 of 60 cases carry a DANFE wrap hazard (see D-47)

## Rendering

| row | cases | invoices | excluded | correct | rate | 95% interval |
|---|---|---|---|---|---|---|
| test rendering=text | 60 | 60 | 0 | 57 | 0.9500 | [0.8630, 0.9829] |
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
| overall | 1561 | 1561 | 1560 | 0.9994 [0.9980, 1.0000] | 0.9994 [0.9980, 1.0000] | 0.9994 [0.9980, 1.0000] | 0.9520 [0.9082, 0.9948] |
| test | 1561 | 1561 | 1560 | 0.9994 [0.9980, 1.0000] | 0.9994 [0.9980, 1.0000] | 0.9994 [0.9980, 1.0000] | 0.9520 [0.9082, 0.9948] |

## Silent errors

| scope | success cases | invoices | silent | rate | 95% interval | payment | other |
|---|---|---|---|---|---|---|---|
| overall | 90 | 60 | 27 | 0.3000 | [0.1990, 0.4251] | 1 | 26 |
| test | 90 | 60 | 27 | 0.3000 | [0.1990, 0.4251] | 1 | 26 |

## Key source

- overall: barcode_agreed 59 of 73, barcode_corrected 2 of 2, model_fallback 2 of 25
- test: barcode_agreed 59 of 73, barcode_corrected 2 of 2, model_fallback 2 of 25

## Repair effect

First pass is what repair budget 0 yields on the same first answers, not an independent repair-0 run (D-66).

- overall: first pass 60 of 100 correct, final 63 of 100, 3 fixed, 2 damaged of 18 repaired
- test: first pass 60 of 100 correct, final 63 of 100, 3 fixed, 2 damaged of 18 repaired

## Failure tags

| tag | values | cases |
|---|---|---|
| dropped_row | 1 | 1 |
| invented_row | 1 | 1 |
| digit_transposition | 5 | 5 |
| digit_substitution | 88 | 18 |
| digit_count | 1 | 1 |
| text_near_miss | 18 | 16 |
| text_wrong | 16 | 15 |
| tax_code_wrong | 8 | 4 |
| untagged | 17 | 8 |

155 wrong values, 17 untagged, tag list failure-tags-1

## Cases

| case_id | status | fields | attempts | hits | findings | total delta | cost | latency ms | trace id |
|---|---|---|---|---|---|---|---|---|---|
| nfe-0003 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00246133 | 231 | 30dad9b9b512336a5385fbf888eb24c7 |
| nfe-0005 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00223345 | 231 | 9a2affabc3fe65e96b64db79df85a220 |
| nfe-0006 | success | 27/27 | 1 | 1/1 | 0E/3W | 0.00 | 0.00304483 | 97 | 638471fd160ad18ac76dd39a08620cc5 |
| nfe-0008 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00229783 | 95 | 07f44fd31f36f0d001feb42981026f99 |
| nfe-0009 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00282108 | 83 | 428405f693c5fba66907ffcb6e81d443 |
| nfe-0010 | success | 27/27 | 1 | 1/1 | 0E/2W | 0.00 | 0.00237970 | 93 | ccbe011d82d5231437b9c91a8fd06df0 |
| nfe-0012 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00312658 | 80 | 8c720fece5c27e6528a00e726dd8d409 |
| nfe-0013 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00189433 | 75 | 4eff39dfbefcc6560ed17add84672822 |
| nfe-0014 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00236583 | 78 | c5a7afb0be59bcbc2ba9e3109967339a |
| nfe-0015 | success | 27/27 | 1 | 1/1 | 0E/7W | 0.00 | 0.00459758 | 91 | 97b428fec18c297af84f2b4b16e03f4a |
| nfe-0016 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00481933 | 84 | ab8ac58ac1c418f5c570725fc4d3c556 |
| nfe-0018 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00513720 | 93 | 3b7c1c9b3a59d4626888e1db6849b551 |
| nfe-0019 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00294608 | 85 | 3f0648843d9bdc8a5211fa555aacf2fa |
| nfe-0020 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00309245 | 81 | 58f4126212a725eeae01b5adcbe79a67 |
| nfe-0021 | success | 27/27 | 1 | 1/1 | 0E/2W | 0.00 | 0.00294020 | 80 | a71ffd836ae2ddd64b04cee8f65325a8 |
| nfe-0022 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00421208 | 83 | c17e962ee4a5babd758ab151feab375c |
| nfe-0025 | success | 27/27 | 1 | 1/1 | 0E/12W | 0.00 | 0.00543833 | 86 | 6cd07cfca45b895fdda8088a14f329e9 |
| nfe-0028 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00403058 | 92 | 1f8a1435cb2835db5e4bbbb53cd3cd81 |
| nfe-0030 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00494845 | 87 | 1e2b282a2aae15b4b96882d450dad844 |
| nfe-0031 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00672320 | 110 | b7099d13777bdff77ec9b86fc2e48af0 |
| nfe-0032 | success | 27/27 | 1 | 1/1 | 0E/9W | 0.00 | 0.00723333 | 89 | 9ff17ddf244b499830402edb0e2e9553 |
| nfe-0034 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00608358 | 89 | 40147865f5575b431db41a9fa009cfa2 |
| nfe-0035 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00534270 | 87 | b347506a17623ac769340c09e52691c5 |
| nfe-0036 | success | 27/27 | 1 | 1/1 | 0E/54W | 0.00 | 0.01149883 | 89 | ec786c7e9279438dec02f782235e5706 |
| nfe-0039 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00743658 | 79 | c8850d77096e436641f458d42fc318f5 |
| nfe-0040 | success | 27/27 | 1 | 1/1 | 0E/11W | 0.00 | 0.00797308 | 79 | 1dbd8237daa6d1f4298e1b8f69b1b5ff |
| nfe-0041 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00666233 | 86 | ad8f3550e990c069c5e73ccb58c0a844 |
| nfe-0043 | success | 27/27 | 1 | 1/1 | 0E/17W | 0.00 | 0.00754345 | 90 | d37e5ca15adf0d424df12dc138a0dd07 |
| nfe-0044 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00765233 | 87 | 6a815cf2befc4167378469e813558b0f |
| nfe-0045 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.02127587 | 104 | a2f29b44df10dd551098470475a2288b |
| nfe-0046 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00215470 | 70 | 9fa9b3501df973efa6fe9ecd5db69f80 |
| nfe-0049 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00191358 | 74 | 17b1d237fd7251582701f7943aed623e |
| nfe-0050 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00199895 | 76 | f6b9152bfad46f55e4509c55497f2629 |
| nfe-0051 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00223108 | 74 | 69052e0585b32a8323ef6937bb63c740 |
| nfe-0052 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00317383 | 81 | 6e4b814681b7f444dfad14b4b610ea8f |
| nfe-0054 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00209045 | 75 | 3ae352d04f8a5dccd344b7e3ec4fa454 |
| nfe-0055 | success | 27/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.00405351 | 79 | e1a4d1e2bf80a18f545cdb13e6cced3f |
| nfe-0056 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00267458 | 72 | 590615d6ddaa50dcdca3dbc0f7d07e3e |
| nfe-0058 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00229508 | 76 | d31fed70c72a45437e0a0dfd92d94a54 |
| nfe-0062 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00315633 | 72 | 633ceffa00cac593ba3693104847cd19 |
| nfe-0063 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00467170 | 88 | 29b31c29a6472653406ef7c20fc240c8 |
| nfe-0065 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00288145 | 73 | 6a4c50178b66c174856d995b403aa726 |
| nfe-0066 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00324170 | 76 | f064528f6e0e82e05ee3cc44b6c66313 |
| nfe-0068 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00451933 | 79 | f2118207257fda90ef48563df62fdb5b |
| nfe-0069 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00451033 | 85 | 554567446f41e25e74581e2f6eb1b129 |
| nfe-0070 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00351533 | 81 | 1f44cda3099e117ef8eb16ae1fd7e224 |
| nfe-0072 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00351783 | 77 | b8fc5060f47225a3beb46f1915ce0fd8 |
| nfe-0073 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00325395 | 79 | 42be2e8e1b505d4a15edc516d040fe51 |
| nfe-0074 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00626145 | 88 | 34cda1db69170d17f2da50627171e822 |
| nfe-0075 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00479720 | 84 | a69678df2fabed1f27bbc0efadd1ae49 |
| nfe-0076 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00621545 | 80 | 7a30f2901629f05f01d371891595ae22 |
| nfe-0078 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00468683 | 76 | 4020ce7f20478e11b9806db560b65ed5 |
| nfe-0080 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00594333 | 89 | c471155000677c2280b19422ae22175f |
| nfe-0081 | success | 27/27 | 3 | 1/3 | 0E/0W | 0.00 | 0.02545219 | 65375 | 31d06ff643c7572732419578da495b07 |
| nfe-0082 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00844158 | 84 | 0836fe7d37d2d15bc514ab7d9b7ca2cb |
| nfe-0083 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.01090545 | 90 | 591ae3481bb767fdf63bb547633c6d95 |
| nfe-0086 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00728670 | 77 | e6709f76c50a73adf9bb857a507f629c |
| nfe-0087 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00742333 | 88 | da4abdb057376a56b63a744b3fbf170f |
| nfe-0089 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00658395 | 81 | 6d795147f36dff9b951b336de847233c |
| nfe-0090 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00883858 | 88 | ddb5a6aae12dab2bcc3ba5fb40c88f44 |
| nfe-0099 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00360983 | 86 | 15921dcbadd07b6bdf9e2e43a21eb615 |
| nfe-0100 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.00479334 | 85 | e9d6749b57d1d700636bc1b48646b704 |
| nfe-0101 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.00642004 | 253 | f71acfd923bf954a848866da492b8b8d |
| nfe-0102 | validation_failed | 27/27 | 3 | 3/3 | 2E/0W | 0.00 | 0.00584975 | 239 | 7f5ebd0542251cb4fb393d7ec951aab0 |
| nfe-0103 | success | 26/27 | 3 | 3/3 | 0E/0W | 0.00 | 0.00847025 | 246 | d3a56ed7d5086a718cd3a24276a663e4 |
| nfe-0104 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00300033 | 230 | 9b87cf9a6df21f62f6b4aed228d6a632 |
| nfe-0105 | validation_failed | 22/27 | 3 | 3/3 | 7E/0W | 0.00 | 0.00662335 | 220 | f5045d02fd4e872dbbf28ad62e3446d8 |
| nfe-0106 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00255133 | 240 | 9baa7980a2b1b143dd722cd4fa9d3322 |
| nfe-0107 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00329783 | 96 | 09df904f671e2eb07bc31f66ca6dcf0b |
| nfe-0108 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00343833 | 92 | 175e9adb00a7036245d5086f2871f937 |
| nfe-0109 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00759683 | 84 | 9f1505b4ba9739bcba35d963f51a65f2 |
| nfe-0110 | validation_failed | 27/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.00675815 | 247 | bd67aa607b6a07b4ee5e98455ffd0e89 |
| nfe-0111 | validation_failed | 26/27 | 3 | 3/3 | 2E/0W | 0.00 | 0.00726725 | 238 | 1ba5bbd499fde5217aef1a67389bc08c |
| nfe-0112 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00280383 | 228 | 70e05e89066aa3780b2f91874da0c33e |
| nfe-0113 | validation_failed | 24/27 | 3 | 3/3 | 10E/0W | 0.00 | 0.00985865 | 215 | 6b3c37209fe59ef63438d5438b42679d |
| nfe-0114 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00376983 | 238 | f82625301d50b109697a3cce238eaec7 |
| nfe-0115 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00286383 | 82 | c8e4c9074f55e52f91fc2aa664ffe22d |
| nfe-0116 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00523083 | 81 | 35cd80fda01115abc439968c71cce7aa |
| nfe-0117 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00488383 | 87 | dc961604234d48fba6381e19e33b93c4 |
| nfe-0118 | validation_failed | 27/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.00654415 | 236 | 134e6feaa8df68a35d16065a038f2ef3 |
| nfe-0119 | validation_failed | 27/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.00669015 | 237 | ab24a802bf62913e21e8e07caa0bc3a4 |
| nfe-0120 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00272883 | 226 | c6622d272318f53084d220962800709b |
| nfe-0121 | validation_failed | 26/27 | 3 | 3/3 | 7E/0W | 0.00 | 0.00856685 | 225 | 9d38c12a2fd70260e8bae9fc6b63c7af |
| nfe-0122 | validation_failed | 27/27 | 3 | 3/3 | 1E/0W | 0.00 | 0.00673915 | 248 | 2b2eecac81937b543f3d4d95e686b3b3 |
| nfe-0131 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00165683 | 80 | e63693c0fd6b994e18c47fff1f08662a |
| nfe-0132 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00161783 | 84 | 8f9bdc3495f4356c0c8add26a041247e |
| nfe-0133 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.00354204 | 88 | 7a61ce27cc3121280b3abc24f2b6b678 |
| nfe-0134 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00177983 | 235 | 01b061fc2d9a0dc5f0065c749cd16e08 |
| nfe-0135 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00169983 | 235 | e93fe60894a0b6e4a95310482aeed924 |
| nfe-0136 | success | 25/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00173183 | 217 | cc5793a4ca2e076aa1fc3071873ec7cb |
| nfe-0137 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00227333 | 216 | 2b3018f227a3fe9c668261f9b6d07531 |
| nfe-0138 | success | 26/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00173133 | 236 | fbbd600e6eb32d21eaff55d3085518a0 |
| nfe-0147 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00269583 | 87 | 25249bf296e976e598d27e54440989d4 |
| nfe-0148 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00398333 | 98 | 4b2e3be5b5146b236d92fd1483d6f64d |
| nfe-0149 | success | 26/27 | 1 | 1/1 | 0E/1W | 0.00 | 0.00361483 | 249 | 96a50e886073a602161863a43198f935 |
| nfe-0150 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00292883 | 235 | b1e9f29222e18da819f8c016dde79103 |
| nfe-0151 | success | 26/27 | 2 | 2/2 | 0E/0W | 0.00 | 0.00519534 | 243 | a1cecb8e75ec79c556b77a984eb39c67 |
| nfe-0152 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00291483 | 216 | 9507f32ce2fe674942bd946064cc854b |
| nfe-0153 | validation_failed | 25/27 | 3 | 3/3 | 10E/1W | 0.00 | 0.00828735 | 215 | 973e5737c953df6f73fee616be5a2210 |
| nfe-0154 | success | 27/27 | 1 | 1/1 | 0E/0W | 0.00 | 0.00260333 | 248 | d14c7a5a26578d01f26d1e28bab62555 |
