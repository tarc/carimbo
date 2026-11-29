# API Coverage — Anthropic Messages API (Phase 6)

> Full coverage by default. Opt-outs are explicit, reasoned decisions.
> Phase 6 extends the existing adapter (`dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs`) by one request member, `output_config.effort` (plan 06-01, D-07, D-58). Every other row records the state the phase keeps. GitHub Actions and the `live-eval` environment are CI configuration created by the maintainer by hand (D-17), not an API integration in code, so they have no row here.

| capability | decision | reason |
|---|---|---|
| messages.create model | INTEGRATE | |
| messages.create max_tokens | INTEGRATE | |
| messages.create system | INTEGRATE | |
| document (PDF) content blocks | INTEGRATE | |
| cache_control prompt caching | INTEGRATE | |
| output_config.format structured outputs | INTEGRATE | |
| output_config.effort | INTEGRATE | |
| tools and tool_result blocks | INTEGRATE | |
| thinking and redacted_thinking blocks in responses (mapped, echoed) | INTEGRATE | |
| usage token classes and stop_reason / stop_details | INTEGRATE | |
| SDK retries (MaxRetries) | INTEGRATE | |
| tool_choice | OPT-OUT | explicitly out of scope: forced tool_choice returns 400 on the current models; structured outputs are used instead (AGENTS.md) |
| thinking request parameter | OPT-OUT | not needed: the gateway sends none, so thinking stays adaptive; `thinking: disabled` is a 400 on Sonnet 5.5, and the published table states the setting (D-50) |
| temperature, top_p, top_k | OPT-OUT | explicitly out of scope: non-default values return 400 on the current Sonnet and Opus models (AGENTS.md) |
| assistant prefill | OPT-OUT | explicitly out of scope: 400 on the current models (AGENTS.md) |
| stop_sequences | OPT-OUT | not needed: schema-constrained output ends on end_turn |
| metadata.user_id | OPT-OUT | not needed: there are no end users |
| streaming | OPT-OUT | not needed: eval calls read whole responses |
| output_config.task_budget (beta) | OPT-OUT | not needed: beta-only and unrelated to extraction |
| Message Batches API | OPT-OUT | not needed yet: the response cache is the reproducibility mechanism, and batch pricing is outside the Phase 6 scope |
| count_tokens | OPT-OUT | not needed: cost is priced from each response's usage |
| Files API | OPT-OUT | not needed: the PDF is sent inline as base64 |
| citations | OPT-OUT | explicitly out of scope: the output is a structured record, not cited prose |
| Models API | OPT-OUT | not needed: model ids are pinned in pricing.json and checked by the endpoint |
| Admin usage and cost API | OPT-OUT | not needed: per-call usage is priced by the versioned pricing table |
