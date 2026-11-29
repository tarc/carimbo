# Phase 6 model probe: claude-haiku-5-5 on PDF plus structured output

Recorded by `dotnet/tools/LlmSpike --model-probe` against the live Anthropic API (plan 06-10, D-04, D-06 step 1).
This record is sanitised: it holds shapes, counts, status codes and parse outcomes only. It contains no provider key,
no request header, no request body, no PDF bytes and no model text.

## Setup

- Run date (UTC): 2026-11-29
- Model: `claude-haiku-5-5`
- Cases: nfe-0002 (text layer, 1 item, 1 page), nfe-0094 (image-only, blur mild, 3 items), nfe-0038 (text layer, 80 items, 2 pages, the longest output)
- Efforts: nfe-0002 at unset, low, medium, high; nfe-0094 at medium; nfe-0038 at low, medium, high
- Max tokens: 16000
- Prompt: `extract-003`; model-facing schema sha256 `acad30b02c8e53842992fbea8f1ad59827c5b3194d10ef8d2a526bce258f3328` (10248 bytes)
- Each call is the first extraction request: no follow-up turns, no document cache breakpoint, no response cache, no HTTP retries
- Probe budget: US$0.2500; a call is skipped when the spend so far plus US$0.0300 would pass the budget

## Result

| # | Case | Effort | Outcome | Stop | Input | Cache read | Cache write | Output | Thinking | Redacted | Schema-valid | Cost | Latency | Model returned |
|---|------|--------|---------|------|-------|------------|-------------|--------|----------|----------|--------------|------|---------|----------------|
| 1 | nfe-0002 | unset | HTTP 200 | EndTurn | 8903 | 0 | 0 | 1418 | 1 | 0 | yes | US$0.0016 | 7.8s | claude-haiku-5-5 |
| 2 | nfe-0002 | low | HTTP 200 | EndTurn | 8903 | 0 | 0 | 1372 | 1 | 0 | yes | US$0.0016 | 5.8s | claude-haiku-5-5 |
| 3 | nfe-0002 | medium | HTTP 200 | EndTurn | 8903 | 0 | 0 | 1281 | 1 | 0 | yes | US$0.0015 | 5.1s | claude-haiku-5-5 |
| 4 | nfe-0002 | high | HTTP 200 | EndTurn | 8903 | 0 | 0 | 2030 | 1 | 0 | yes | US$0.0019 | 7.7s | claude-haiku-5-5 |
| 5 | nfe-0094 | medium | HTTP 200 | EndTurn | 7248 | 0 | 0 | 2847 | 1 | 0 | yes | US$0.0021 | 11.6s | claude-haiku-5-5 |
| 6 | nfe-0038 | low | HTTP 200 | MaxTokens | 16881 | 0 | 0 | 16000 | 1 | 0 | no | US$0.0097 | 47.2s | claude-haiku-5-5 |
| 7 | nfe-0038 | medium | HTTP 200 | MaxTokens | 16881 | 0 | 0 | 16000 | 1 | 0 | no | US$0.0097 | 46.2s | claude-haiku-5-5 |
| 8 | nfe-0038 | high | HTTP 200 | MaxTokens | 16881 | 0 | 0 | 16000 | 1 | 0 | no | US$0.0097 | 45.6s | claude-haiku-5-5 |

**Verdict:** PASS

PASS means the medium-effort calls on nfe-0002 and nfe-0094 returned HTTP 200, stop reason end_turn and a schema-valid invoice, and low, medium and high were each accepted without a 400.
- medium on nfe-0002: yes; medium on nfe-0094: yes
- accepted without a 400: low yes, medium yes, high yes

## Findings

- Thinking at the default effort (effort unset, nfe-0002): 1 thinking and 0 redacted-thinking blocks, 1418 output tokens.
- Output tokens per effort (nfe-0002: unset 1418, low 1372, medium 1281, high 2030; nfe-0094: medium 2847; nfe-0038: low 16000, medium 16000, high 16000).
- Truncation on nfe-0038 (80 items): max_tokens 16000 was hit at effort low, medium, high.
- Pricing used `claude-haiku-5-5` from pricing.json (version `anthropic-2026-11-12`): every returned call priced: yes.

## Spend

- Total: US$0.0378
- Budget: US$0.2500; within budget: True
- Calls sent: 8 of 8
