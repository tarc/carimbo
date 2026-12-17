# carimbo task runner (D-13): one command per stack, the contract chain, and the live skeleton loop.
# Run every recipe from the repo root. CI calls exactly these recipes (D-14).

set shell := ["bash", "-euo", "pipefail", "-c"]

# Command that regenerates python/src/carimbo_models/generated.py from schema/invoice.schema.json.
# The input path string must stay identical on every run: the generated header records it.
codegen := "datamodel-codegen --input schema/invoice.schema.json --input-file-type jsonschema --output-model-type pydantic_v2.BaseModel --use-annotated --field-constraints --use-standard-collections --use-union-operator --target-python-version 3.12 --use-title-as-name --reuse-model --disable-timestamp --formatters ruff-format ruff-check --output python/src/carimbo_models/generated.py"

# Same command for the Decision: schema/decision.schema.json to python/src/carimbo_models/decision_generated.py.
# Its input path string must stay identical too; every flag matches `codegen` so the two outputs format alike.
codegen_decision := "datamodel-codegen --input schema/decision.schema.json --input-file-type jsonschema --output-model-type pydantic_v2.BaseModel --use-annotated --field-constraints --use-standard-collections --use-union-operator --target-python-version 3.12 --use-title-as-name --reuse-model --disable-timestamp --formatters ruff-format ruff-check --output python/src/carimbo_models/decision_generated.py"

# List the recipes.
default:
    @"{{ just_executable() }}" --justfile "{{ justfile() }}" --list

# .NET: build with warnings as errors, verify formatting, run the xUnit v3 tests.
dotnet-check:
    dotnet build dotnet/Carimbo.slnx -warnaserror
    dotnet format dotnet/Carimbo.slnx --verify-no-changes
    cd dotnet && dotnet test

# Python: sync from the lock, lint, format-check, type-check, run the default pytest selection.
py-check:
    uv sync --project python --locked
    uv run --project python ruff check python
    uv run --project python ruff format --check python
    uv run --project python pyright -p python
    uv run --project python pytest python/tests -q

# Regenerate schema/*.json from the .NET Domain and the Pydantic models from the schema.
schema:
    dotnet run --project dotnet/tools/SchemaExport
    uv run --project python {{ codegen }}
    uv run --project python {{ codegen_decision }}

# Fail when a regeneration differs from the last commit, staged or not, or leaves an untracked artifact (DOM-08).
schema-check:
    "{{ just_executable() }}" --justfile "{{ justfile() }}" schema
    git diff --exit-code HEAD -- schema python/src/carimbo_models
    untracked="$(git ls-files --others --exclude-standard -- schema python/src/carimbo_models)"; if [ -n "$untracked" ]; then echo "schema-check: the regeneration left untracked files:" >&2; echo "$untracked" >&2; exit 1; fi

# Regenerate data/contract/eval-responses/*.json and data/contract/decision-responses/*.json from the .NET tests (API-04, D-32, D-36).
golden:
    cd dotnet && CARIMBO_UPDATE_GOLDEN=1 dotnet test --project tests/Carimbo.Api.Tests -- --filter-class Carimbo.Api.Tests.GoldenResponseTests --filter-class Carimbo.Api.Tests.DecisionGoldenResponseTests

# Regenerate the seeded synthetic dataset in data/skeleton.
datagen:
    uv run --project python carimbo-datagen build

# Fail unless a regeneration from the seed is byte-identical to data/skeleton.
datagen-check:
    uv run --project python carimbo-datagen check

# Regenerate data/decision from the skeleton cases and the specs in dotnet/tools/DecisionCases.
decision-cases:
    dotnet run --project dotnet/tools/DecisionCases

# Regenerate the seeded synthetic dataset in data/dataset.
dataset:
    uv run --project python carimbo-datagen dataset-build

# Fail unless a regeneration from the seed is byte-identical to data/dataset.
dataset-check:
    uv run --project python carimbo-datagen dataset-check

# Fail unless a regeneration is byte-identical to data/decision.
decision-cases-check:
    dotnet run --project dotnet/tools/DecisionCases -- --check

# End to end: committed cases over real HTTP to a graded summary, against a scripted model (needs dotnet).
e2e:
    uv run --project python pytest python/tests -q -m e2e

# Fail unless the decision records D-18 to D-73 and the spike recommendation, schema probe, agent probe and model probe results are present.
docs-check:
    #!/usr/bin/env bash
    set -euo pipefail
    for id in D-18 D-19 D-20 D-21 D-22 D-23 D-24 D-25 D-26 D-27 D-28 D-29 D-30 D-31 D-32 D-33 D-34 D-35 D-36 D-37 D-38 D-39 D-40 D-41 D-42 D-43 D-44 D-45 D-46 D-47 D-48 D-49 D-50 D-51 D-52 D-53 D-54 D-55 D-56 D-57 D-58 D-59 D-60 D-61 D-62 D-63 D-64 D-65 D-66 D-67 D-68 D-69 D-70 D-71 D-72 D-73; do
      grep -qE "^## ${id} " docs/DECISIONS.md || { echo "docs/DECISIONS.md has no '## ${id} ' heading" >&2; exit 1; }
    done
    grep -qE '^## Recommendation' docs/spikes/01-llm-gateway.md \
      || { echo "docs/spikes/01-llm-gateway.md has no Recommendation section" >&2; exit 1; }
    grep -qE '^## Result' docs/spikes/02-schema-probe.md \
      || { echo "docs/spikes/02-schema-probe.md has no Result section" >&2; exit 1; }
    grep -qE '^## Result' docs/spikes/03-agent-probe.md \
      || { echo "docs/spikes/03-agent-probe.md has no Result section" >&2; exit 1; }
    grep -qE '^## Result' docs/spikes/04-haiku-55-probe.md \
      || { echo "docs/spikes/04-haiku-55-probe.md has no Result section" >&2; exit 1; }
    echo "docs ok"

# Fail when a tracked file holds a provider-key-shaped string (sk-ant-<kind><NN>-<8+ key characters>).
secrets-check:
    #!/usr/bin/env bash
    set -euo pipefail
    if git grep -nE 'sk-ant-[a-z]+[0-9]{2}-[A-Za-z0-9_-]{8,}'; then
      echo "secrets-check: key-shaped string in a tracked file (lines above)" >&2
      exit 1
    fi
    echo "secrets ok"

# Every offline gate: both stacks, the contract chain, dataset identity, e2e, docs and secrets.
check: dotnet-check py-check schema-check datagen-check dataset-check decision-cases-check e2e docs-check secrets-check

# Run a command with the provider key available (D-10). Presence is tested, the value is never printed.
[positional-arguments]
_with-provider-key +cmd:
    #!/usr/bin/env bash
    set -euo pipefail
    # 1. Already exported: cloud environment, a reviewer's export, or a session launched with secretspec run.
    if [ -n "${CARIMBO_ANTHROPIC_API_KEY:-}" ] || [ -n "${ANTHROPIC_API_KEY:-}" ]; then
      exec "$@"
    fi
    # 2. secretspec is optional. secretspec.toml declares the key optional, so this branch always
    #    runs the command; the command's own presence check then reports a key that was never stored.
    #    An agent caller must supply an access reason.
    if command -v secretspec >/dev/null 2>&1 && [ -f secretspec.toml ]; then
      export SECRETSPEC_REASON="${SECRETSPEC_REASON:-carimbo live recipe: Anthropic model calls}"
      exec secretspec run -- "$@"
    fi
    # 3. Neither.
    echo "provider key unset: export CARIMBO_ANTHROPIC_API_KEY (fallback ANTHROPIC_API_KEY), or store it with: secretspec set CARIMBO_ANTHROPIC_API_KEY (see README)" >&2
    exit 2

# LLM gateway spike, live (paid, capped at US$1.00). Rewrites docs/spikes/01-llm-gateway.md and its fixtures.
spike-live:
    "{{ just_executable() }}" --justfile "{{ justfile() }}" _with-provider-key dotnet run --project dotnet/tools/LlmSpike -- --live --budget-usd 1.00 --cases data/skeleton --out docs/spikes/01-llm-gateway.md --fixtures dotnet/tests/Carimbo.Llm.Tests/Fixtures

# Live schema probe (paid, capped at US$0.25). Rewrites docs/spikes/02-schema-probe.md.
schema-probe:
    "{{ just_executable() }}" --justfile "{{ justfile() }}" _with-provider-key dotnet run --project dotnet/tools/LlmSpike -- --schema-probe --budget-usd 0.25 --cases data/skeleton --out docs/spikes/02-schema-probe.md

# Live agent probe (paid, capped at US$0.10). Rewrites docs/spikes/03-agent-probe.md.
agent-probe:
    "{{ just_executable() }}" --justfile "{{ justfile() }}" _with-provider-key dotnet run --project dotnet/tools/LlmSpike -- --agent-probe --budget-usd 0.10 --cases data/decision --out docs/spikes/03-agent-probe.md

# Live model probe (paid, capped at US$0.25). Rewrites docs/spikes/04-haiku-55-probe.md.
model-probe:
    "{{ just_executable() }}" --justfile "{{ justfile() }}" _with-provider-key dotnet run --project dotnet/tools/LlmSpike -- --model-probe --budget-usd 0.25 --cases data/dataset --out docs/spikes/04-haiku-55-probe.md

# Live skeleton: generate-check, start the Api, extract the three cases with Claude, grade (paid, capped per run).
# The first argument is the cost cap in USD; the second sets the repair budget (0 disables repair).
# The third is the cache mode, recorded under .cache/llm: read_write (default) answers from the cache and stores misses,
# read_only replays the last recorded answers with zero model calls and needs no provider key (the Api runs in replay-only
# mode with both key variables unset; CARIMBO_REPLAY_CACHE_DIR names another directory to replay, for read_only only),
# refresh calls the model again and records the new answers, off bypasses the cache for this run.
# read_write, refresh and off need the provider key and keep the cap.
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('max_repairs', pattern='[0-5]')]
[arg('cache_mode', pattern='off|read_write|read_only|refresh')]
[positional-arguments]
skeleton max_cost="1.00" max_repairs="2" cache_mode="read_write":
    #!/usr/bin/env bash
    set -euo pipefail
    max_cost="$1"
    max_repairs="$2"
    cache_mode="$3"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    if [ "${cache_mode}" = "read_only" ]; then
      exec "${just_cmd[@]}" _skeleton-run "${max_cost}" "${max_repairs}" "${cache_mode}"
    fi
    exec "${just_cmd[@]}" _with-provider-key "${just_cmd[@]}" _skeleton-run "${max_cost}" "${max_repairs}" "${cache_mode}"

# The skeleton steps. In read_only no key is needed; in the other modes it runs inside _with-provider-key, so the key is already in the environment.
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('max_repairs', pattern='[0-5]')]
[arg('cache_mode', pattern='off|read_write|read_only|refresh')]
[positional-arguments]
_skeleton-run max_cost max_repairs cache_mode:
    #!/usr/bin/env bash
    set -euo pipefail
    max_cost="$1"
    max_repairs="$2"
    cache_mode="$3"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    base_url="http://127.0.0.1:5080"

    # 1. read_only replays recorded answers and needs no provider key (D-12): the Api and the client run with both key
    #    variables unset and the Api in replay-only mode, over the directory CARIMBO_REPLAY_CACHE_DIR names (default .cache/llm).
    #    Every other mode keeps the provider-key check and .cache/llm.
    cache_dir="${PWD}/.cache/llm"
    key_env=(env)
    replay_env=()
    if [ "${cache_mode}" = "read_only" ]; then
      cache_dir="${CARIMBO_REPLAY_CACHE_DIR:-${cache_dir}}"
      key_env=(env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY)
      replay_env=(Llm__Replay=true)
    elif [ -z "${CARIMBO_ANTHROPIC_API_KEY:-}" ] && [ -z "${ANTHROPIC_API_KEY:-}" ]; then
      echo "provider key unset: export CARIMBO_ANTHROPIC_API_KEY (fallback ANTHROPIC_API_KEY), or store it with: secretspec set CARIMBO_ANTHROPIC_API_KEY" >&2
      exit 2
    fi

    # 2. Ephemeral eval key, valid for this run only (not a provider key).
    CARIMBO_EVAL_API_KEY="$("${key_env[@]}" uv run --project python python -c 'import secrets; print(secrets.token_urlsafe(32))')"
    export CARIMBO_EVAL_API_KEY

    # 3. The committed cases are the inputs.
    "${just_cmd[@]}" datagen-check

    # 4. Build the Api, start it in the background on loopback, and stop it however this script exits.
    if curl -fsS --max-time 2 "${base_url}/healthz" >/dev/null 2>&1; then
      echo "something already answers on ${base_url}; stop it first" >&2
      exit 2
    fi
    work_dir="$(mktemp -d)"
    api_pid=""
    stop_api() {
      if [ -n "${api_pid}" ] && kill -0 "${api_pid}" 2>/dev/null; then
        kill "${api_pid}" 2>/dev/null || true
        wait "${api_pid}" 2>/dev/null || true
      fi
      api_pid=""
    }
    cleanup() { stop_api; rm -rf "${work_dir}"; }
    trap cleanup EXIT
    dotnet build dotnet/src/Carimbo.Api -c Release --nologo -v q -o "${work_dir}/api"
    "${key_env[@]}" ASPNETCORE_ENVIRONMENT=Development DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 \
      Extraction__MaxRepairs="${max_repairs}" \
      ${replay_env[@]+"${replay_env[@]}"} \
      Llm__Cache__Directory="${cache_dir}" \
      dotnet "${work_dir}/api/Carimbo.Api.dll" --urls "${base_url}" >"${work_dir}/api.log" 2>&1 &
    api_pid=$!

    # 5. Wait for /healthz, at most 120 s.
    healthy=0
    for _ in $(seq 1 240); do
      if ! kill -0 "${api_pid}" 2>/dev/null; then
        echo "the Api exited early; log:" >&2
        tail -n 30 "${work_dir}/api.log" >&2
        exit 1
      fi
      if curl -fsS --max-time 2 "${base_url}/healthz" >/dev/null 2>&1; then
        healthy=1
        break
      fi
      sleep 0.5
    done
    if [ "${healthy}" -ne 1 ]; then
      echo "the Api was not healthy after 120 s; log:" >&2
      tail -n 30 "${work_dir}/api.log" >&2
      exit 1
    fi
    grep -m1 'model gateway' "${work_dir}/api.log" || true
    if [ "${cache_mode}" = "read_only" ] && ! grep -q 'model gateway: replay-only' "${work_dir}/api.log"; then
      echo "the Api did not start in replay-only mode; refusing to continue" >&2
      exit 2
    fi

    # 6. Run the cases, stop the Api, then grade whatever was recorded.
    run_dir="evals/runs/skeleton-$(date -u +%Y%m%dT%H%M%SZ)"
    run_rc=0
    "${key_env[@]}" uv run --project python carimbo-evals run --cases data/skeleton --out "${run_dir}" \
      --max-cost-usd "${max_cost}" --cache-mode "${cache_mode}" || run_rc=$?
    stop_api
    grade_rc=0
    if [ -f "${run_dir}/cases.jsonl" ]; then
      "${key_env[@]}" uv run --project python carimbo-evals grade --run "${run_dir}" || grade_rc=$?
    fi

    # 7. Where to read the result.
    echo "summary: ${run_dir}/summary.md"
    if [ -n "${OTEL_EXPORTER_OTLP_ENDPOINT:-}" ]; then
      echo "traces: http://localhost:16686/search?service=carimbo-api"
    fi
    if [ "${run_rc}" -ne 0 ]; then
      exit "${run_rc}"
    fi
    exit "${grade_rc}"

# Live dev split: dataset-check, start the Api, extract the 54 `dev` cases of data/dataset with Claude, grade (paid).
# The cap is US$2.50 per run, for this recipe only (the other live recipes keep US$1.00). The first argument is the cost
# cap in USD; the second is the cache mode, recorded under .cache/llm, with the same meaning as in `skeleton`:
# read_write (default) answers from the cache and stores misses, read_only replays the last recorded answers with zero
# model calls and needs no provider key (replay-only Api, both key variables unset, CARIMBO_REPLAY_CACHE_DIR for another
# directory), refresh calls the model again, off bypasses the cache.
# The repair budget is the Api default (2). The `test` split has no recipe in Phase 5: nothing here passes it to a live run.
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('cache_mode', pattern='off|read_write|read_only|refresh')]
[positional-arguments]
dev-split max_cost="2.50" cache_mode="read_write":
    #!/usr/bin/env bash
    set -euo pipefail
    max_cost="$1"
    cache_mode="$2"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    if [ "${cache_mode}" = "read_only" ]; then
      exec "${just_cmd[@]}" _dev-split-run "${max_cost}" "${cache_mode}"
    fi
    exec "${just_cmd[@]}" _with-provider-key "${just_cmd[@]}" _dev-split-run "${max_cost}" "${cache_mode}"

# The dev-split steps. In read_only no key is needed; in the other modes it runs inside _with-provider-key, so the key is already in the environment.
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('cache_mode', pattern='off|read_write|read_only|refresh')]
[positional-arguments]
_dev-split-run max_cost cache_mode:
    #!/usr/bin/env bash
    set -euo pipefail
    max_cost="$1"
    cache_mode="$2"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    base_url="http://127.0.0.1:5080"

    # 1. read_only replays recorded answers and needs no provider key (D-12): the Api and the client run with both key
    #    variables unset and the Api in replay-only mode, over the directory CARIMBO_REPLAY_CACHE_DIR names (default .cache/llm).
    #    Every other mode keeps the provider-key check and .cache/llm.
    cache_dir="${PWD}/.cache/llm"
    key_env=(env)
    replay_env=()
    if [ "${cache_mode}" = "read_only" ]; then
      cache_dir="${CARIMBO_REPLAY_CACHE_DIR:-${cache_dir}}"
      key_env=(env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY)
      replay_env=(Llm__Replay=true)
    elif [ -z "${CARIMBO_ANTHROPIC_API_KEY:-}" ] && [ -z "${ANTHROPIC_API_KEY:-}" ]; then
      echo "provider key unset: export CARIMBO_ANTHROPIC_API_KEY (fallback ANTHROPIC_API_KEY), or store it with: secretspec set CARIMBO_ANTHROPIC_API_KEY" >&2
      exit 2
    fi

    # 2. Ephemeral eval key, valid for this run only (not a provider key).
    CARIMBO_EVAL_API_KEY="$("${key_env[@]}" uv run --project python python -c 'import secrets; print(secrets.token_urlsafe(32))')"
    export CARIMBO_EVAL_API_KEY

    # 3. The committed dataset is the input.
    "${just_cmd[@]}" dataset-check

    # 4. Build the Api, start it in the background on loopback, and stop it however this script exits.
    if curl -fsS --max-time 2 "${base_url}/healthz" >/dev/null 2>&1; then
      echo "something already answers on ${base_url}; stop it first" >&2
      exit 2
    fi
    work_dir="$(mktemp -d)"
    api_pid=""
    stop_api() {
      if [ -n "${api_pid}" ] && kill -0 "${api_pid}" 2>/dev/null; then
        kill "${api_pid}" 2>/dev/null || true
        wait "${api_pid}" 2>/dev/null || true
      fi
      api_pid=""
    }
    cleanup() { stop_api; rm -rf "${work_dir}"; }
    trap cleanup EXIT
    dotnet build dotnet/src/Carimbo.Api -c Release --nologo -v q -o "${work_dir}/api"
    "${key_env[@]}" ASPNETCORE_ENVIRONMENT=Development DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 \
      ${replay_env[@]+"${replay_env[@]}"} \
      Llm__Cache__Directory="${cache_dir}" \
      dotnet "${work_dir}/api/Carimbo.Api.dll" --urls "${base_url}" >"${work_dir}/api.log" 2>&1 &
    api_pid=$!

    # 5. Wait for /healthz, at most 120 s.
    healthy=0
    for _ in $(seq 1 240); do
      if ! kill -0 "${api_pid}" 2>/dev/null; then
        echo "the Api exited early; log:" >&2
        tail -n 30 "${work_dir}/api.log" >&2
        exit 1
      fi
      if curl -fsS --max-time 2 "${base_url}/healthz" >/dev/null 2>&1; then
        healthy=1
        break
      fi
      sleep 0.5
    done
    if [ "${healthy}" -ne 1 ]; then
      echo "the Api was not healthy after 120 s; log:" >&2
      tail -n 30 "${work_dir}/api.log" >&2
      exit 1
    fi
    grep -m1 'model gateway' "${work_dir}/api.log" || true
    if [ "${cache_mode}" = "read_only" ] && ! grep -q 'model gateway: replay-only' "${work_dir}/api.log"; then
      echo "the Api did not start in replay-only mode; refusing to continue" >&2
      exit 2
    fi

    # 6. Run the dev cases, stop the Api, then grade whatever was recorded.
    run_dir="evals/runs/dev-split-$(date -u +%Y%m%dT%H%M%SZ)"
    run_rc=0
    "${key_env[@]}" uv run --project python carimbo-evals run --cases data/dataset --split dev --out "${run_dir}" \
      --max-cost-usd "${max_cost}" --cache-mode "${cache_mode}" || run_rc=$?
    stop_api
    grade_rc=0
    if [ -f "${run_dir}/cases.jsonl" ]; then
      "${key_env[@]}" uv run --project python carimbo-evals grade --run "${run_dir}" --cases data/dataset || grade_rc=$?
    fi

    # 7. Where to read the result.
    echo "summary: ${run_dir}/summary.md"
    if [ -n "${OTEL_EXPORTER_OTLP_ENDPOINT:-}" ]; then
      echo "traces: http://localhost:16686/search?service=carimbo-api"
    fi
    if [ "${run_rc}" -ne 0 ]; then
      exit "${run_rc}"
    fi
    exit "${grade_rc}"

# Phase 6 paid recipe (D-50): one capped run of data/dataset on any model and effort, then grade. Used for the dev run,
# the Sonnet check and both held-out runs. Model, effort, cost cap (US$) and reserve (US$) are typed every time: the cap
# is per run, the Phase 6 total is US$12, and a small cap needs a reserve below it. Prompt extract-003, repair budget 2,
# max_tokens 32000 (D-59) and cache mode read_write (recorded under .cache/llm) are fixed here so every published run
# is configured alike.
# Case selection goes in the trailing flags, passed exactly as typed: split, case, CI subset, resume. A run of the
# held-out cases also needs the D-49 flag, typed by the person running it and never written in this file.
# EVAL_RUN_DIR reuses that run directory (with the runner's resume flag among the trailing flags) after an interruption.
[arg('model', pattern='[A-Za-z0-9._-]+')]
[arg('effort', pattern='low|medium|high|xhigh|max')]
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('reserve', pattern='[0-9]+(\.[0-9]+)?')]
[positional-arguments]
eval-run model effort max_cost reserve *flags:
    "{{ just_executable() }}" --justfile "{{ justfile() }}" _with-provider-key "{{ just_executable() }}" --justfile "{{ justfile() }}" _eval-run "$@"

# The eval-run steps. Runs inside _with-provider-key, so the provider key is already in the environment.
[arg('model', pattern='[A-Za-z0-9._-]+')]
[arg('effort', pattern='low|medium|high|xhigh|max')]
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('reserve', pattern='[0-9]+(\.[0-9]+)?')]
[positional-arguments]
_eval-run model effort max_cost reserve *flags:
    #!/usr/bin/env bash
    set -euo pipefail
    model="$1"
    effort="$2"
    max_cost="$3"
    reserve="$4"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    base_url="http://127.0.0.1:5080"

    # 1. A provider key is required here (value never shown).
    if [ -z "${CARIMBO_ANTHROPIC_API_KEY:-}" ] && [ -z "${ANTHROPIC_API_KEY:-}" ]; then
      echo "provider key unset: export CARIMBO_ANTHROPIC_API_KEY (fallback ANTHROPIC_API_KEY), or store it with: secretspec set CARIMBO_ANTHROPIC_API_KEY" >&2
      exit 2
    fi

    # 2. Ephemeral eval key, valid for this run only.
    CARIMBO_EVAL_API_KEY="$(uv run --project python python -c 'import secrets; print(secrets.token_urlsafe(32))')"
    export CARIMBO_EVAL_API_KEY

    # 3. The committed dataset is the input.
    "${just_cmd[@]}" dataset-check

    # 4. Build the Api, start it in the background on loopback, and stop it however this script exits.
    if curl -fsS --max-time 2 "${base_url}/healthz" >/dev/null 2>&1; then
      echo "something already answers on ${base_url}; stop it first" >&2
      exit 2
    fi
    work_dir="$(mktemp -d)"
    api_pid=""
    stop_api() {
      if [ -n "${api_pid}" ] && kill -0 "${api_pid}" 2>/dev/null; then
        kill "${api_pid}" 2>/dev/null || true
        wait "${api_pid}" 2>/dev/null || true
      fi
      api_pid=""
    }
    cleanup() { stop_api; rm -rf "${work_dir}"; }
    trap cleanup EXIT
    dotnet build dotnet/src/Carimbo.Api -c Release --nologo -v q -o "${work_dir}/api"
    ASPNETCORE_ENVIRONMENT=Development DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 \
      Llm__Cache__Directory="${PWD}/.cache/llm" \
      dotnet "${work_dir}/api/Carimbo.Api.dll" --urls "${base_url}" >"${work_dir}/api.log" 2>&1 &
    api_pid=$!

    # 5. Wait for /healthz, at most 120 s.
    healthy=0
    for _ in $(seq 1 240); do
      if ! kill -0 "${api_pid}" 2>/dev/null; then
        echo "the Api exited early; log:" >&2
        tail -n 30 "${work_dir}/api.log" >&2
        exit 1
      fi
      if curl -fsS --max-time 2 "${base_url}/healthz" >/dev/null 2>&1; then
        healthy=1
        break
      fi
      sleep 0.5
    done
    if [ "${healthy}" -ne 1 ]; then
      echo "the Api was not healthy after 120 s; log:" >&2
      tail -n 30 "${work_dir}/api.log" >&2
      exit 1
    fi
    grep -m1 'model gateway' "${work_dir}/api.log" || true

    # 6. Run the selected cases, stop the Api, then grade whatever was recorded.
    run_dir="${EVAL_RUN_DIR:-evals/runs/${model}-$(date -u +%Y%m%dT%H%M%SZ)}"
    run_rc=0
    uv run --project python carimbo-evals run --cases data/dataset --out "${run_dir}" \
      --model "${model}" --effort "${effort}" --prompt-version extract-003 --max-repairs 2 --max-tokens 32000 \
      --max-cost-usd "${max_cost}" --reserve-usd "${reserve}" --cache-mode read_write \
      "${@:5}" || run_rc=$?
    stop_api
    grade_rc=0
    if [ -f "${run_dir}/cases.jsonl" ]; then
      uv run --project python carimbo-evals grade --run "${run_dir}" --cases data/dataset || grade_rc=$?
    fi

    # 7. Where to read the result.
    echo "summary: ${run_dir}/summary.md"
    if [ -n "${OTEL_EXPORTER_OTLP_ENDPOINT:-}" ]; then
      echo "traces: http://localhost:16686/search?service=carimbo-api"
    fi
    if [ "${run_rc}" -ne 0 ]; then
      exit "${run_rc}"
    fi
    exit "${grade_rc}"

# The live tier (D-57), dispatched by hand from GitHub (.github/workflows/live-eval.yml) and never a required check.
# The inputs arrive as LIVE_MODEL (claude-haiku-5-5, the only model the US$0.25 ceiling can complete; D-63) and LIVE_MAX_COST_USD
# (a decimal above 0 and at most 0.25, default 0.25). They are checked here, before the key lookup, so a bad input is refused
# with exit 2 and never reaches the provider key or the shell of the run script.

# Live tier (paid, capped at US$0.25): the 20 CI-subset dev cases with the cache off; reports scores, fails only on a cost-cap stop, harness errors, a grading failure, a missing summary or infrastructure failures.
live-ci:
    #!/usr/bin/env bash
    set -euo pipefail
    model="${LIVE_MODEL:-claude-haiku-5-5}"
    cap="${LIVE_MAX_COST_USD:-0.25}"
    case "${model}" in
      claude-haiku-5-5) ;;
      *)
        echo "LIVE_MODEL must be claude-haiku-5-5" >&2
        exit 2
        ;;
    esac
    # A decimal above 0 and at most 0.25, checked as a Decimal and never by string comparison. The value goes in as an
    # argument, not into the code.
    if ! uv run --project python python -I -c 'import re, sys; from decimal import Decimal; v = sys.argv[1]; sys.exit(0 if re.fullmatch(r"[0-9]+(\.[0-9]+)?", v) and 0 < Decimal(v) <= Decimal("0.25") else 1)' "${cap}"; then
      echo "LIVE_MAX_COST_USD must be a decimal above 0 and at most 0.25" >&2
      exit 2
    fi
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    exec "${just_cmd[@]}" _with-provider-key "${just_cmd[@]}" _live-ci-run "${model}" "${cap}"

# The live tier steps. Runs inside _with-provider-key, so the provider key is already in the environment (value never shown).
# The split, the CI subset and the cache mode are fixed here and no input reaches them: the held-out split cannot be selected.
[arg('model', pattern='claude-haiku-5-5')]
[arg('cap', pattern='[0-9]+(\.[0-9]+)?')]
[positional-arguments]
_live-ci-run model cap:
    #!/usr/bin/env bash
    set -euo pipefail
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    base_url="http://127.0.0.1:5080"
    model="$1"
    cap="$2"

    # 1. Effort and reserve per model. The reserve is 1.5 times the largest single-case cost measured on that model, up to the cent.
    # Sonnet 5.5 is not offered (D-63): its 0.18 reserve and about US$0.066 per case cannot fit 20 cases under the US$0.25 ceiling.
    case "${model}" in
      # Effort medium: 06-12-SUMMARY.md EFFORT_HAIKU. Reserve: 06-13-SUMMARY.md, largest Haiku 5.5 dev case US$0.01649035.
      claude-haiku-5-5) effort=medium; reserve=0.03 ;;
      *)
        echo "LIVE_MODEL must be claude-haiku-5-5" >&2
        exit 2
        ;;
    esac

    # 2. A provider key is required here (value never shown).
    if [ -z "${CARIMBO_ANTHROPIC_API_KEY:-}" ] && [ -z "${ANTHROPIC_API_KEY:-}" ]; then
      echo "provider key unset: export CARIMBO_ANTHROPIC_API_KEY (fallback ANTHROPIC_API_KEY), or store it with: secretspec set CARIMBO_ANTHROPIC_API_KEY" >&2
      exit 2
    fi

    # 3. Ephemeral eval key, valid for this run only.
    CARIMBO_EVAL_API_KEY="$(uv run --project python python -c 'import secrets; print(secrets.token_urlsafe(32))')"
    export CARIMBO_EVAL_API_KEY

    # 4. The committed dataset is the input.
    "${just_cmd[@]}" dataset-check

    # 5. Build the Api, start it in the background on loopback with the response cache off, and stop it however this script exits.
    if curl -fsS --max-time 2 "${base_url}/healthz" >/dev/null 2>&1; then
      echo "something already answers on ${base_url}; stop it first" >&2
      exit 2
    fi
    work_dir="$(mktemp -d)"
    api_pid=""
    stop_api() {
      if [ -n "${api_pid}" ] && kill -0 "${api_pid}" 2>/dev/null; then
        kill "${api_pid}" 2>/dev/null || true
        wait "${api_pid}" 2>/dev/null || true
      fi
      api_pid=""
    }
    cleanup() { stop_api; rm -rf "${work_dir}"; }
    trap cleanup EXIT
    dotnet build dotnet/src/Carimbo.Api -c Release --nologo -v q -o "${work_dir}/api"
    ASPNETCORE_ENVIRONMENT=Development DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 \
      Llm__Cache__Mode=off \
      dotnet "${work_dir}/api/Carimbo.Api.dll" --urls "${base_url}" >"${work_dir}/api.log" 2>&1 &
    api_pid=$!

    # 6. Wait for /healthz, at most 120 s. A host that does not start is a failure (exit 1).
    healthy=0
    for _ in $(seq 1 240); do
      if ! kill -0 "${api_pid}" 2>/dev/null; then
        echo "the Api exited early; log:" >&2
        tail -n 30 "${work_dir}/api.log" >&2
        exit 1
      fi
      if curl -fsS --max-time 2 "${base_url}/healthz" >/dev/null 2>&1; then
        healthy=1
        break
      fi
      sleep 0.5
    done
    if [ "${healthy}" -ne 1 ]; then
      echo "the Api was not healthy after 120 s; log:" >&2
      tail -n 30 "${work_dir}/api.log" >&2
      exit 1
    fi
    grep -m1 'model gateway' "${work_dir}/api.log" || true

    # 7. Run the 20 CI-subset dev cases, stop the Api, then grade whatever was recorded.
    run_dir="evals/runs/live-$(date -u +%Y%m%dT%H%M%SZ)"
    run_rc=0
    uv run --project python carimbo-evals run --cases data/dataset --split dev --ci-subset --out "${run_dir}" \
      --model "${model}" --effort "${effort}" --prompt-version extract-003 --max-repairs 2 --max-tokens 32000 \
      --cache-mode off --max-cost-usd "${cap}" --reserve-usd "${reserve}" || run_rc=$?
    stop_api
    # A grading failure is kept, not swallowed: it fails the job in step 10, after the summary and compare output are written.
    grade_rc=0
    if [ -f "${run_dir}/cases.jsonl" ]; then
      uv run --project python carimbo-evals grade --run "${run_dir}" --cases data/dataset || grade_rc=$?
    fi

    # 8. Compare against the published Haiku 5.5 dev run the baseline names. A refusal (another model, say) is printed, not fatal.
    baseline_source="$(uv run --project python python -c 'import json; print(json.load(open("evals/gate/ci-subset.json"))["source"])')"
    compare_text="${run_dir}/compare.txt"
    if [ -f "${run_dir}/summary.json" ]; then
      uv run --project python carimbo-evals compare --first "${baseline_source}" --second "${run_dir}" >"${compare_text}" 2>&1 || true
    else
      echo "no summary.json to compare" >"${compare_text}"
    fi

    # 9. Where to read the result: the job summary on GitHub, the console otherwise.
    echo "summary: ${run_dir}/summary.md"
    cat "${compare_text}"
    if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
      {
        echo "## Live eval: ${model}, effort ${effort}, cap US\$${cap}"
        echo
        if [ -f "${run_dir}/summary.md" ]; then cat "${run_dir}/summary.md"; else echo "No summary was written."; fi
        echo
        echo "## Compare against ${baseline_source}"
        echo
        cat "${compare_text}"
      } >>"${GITHUB_STEP_SUMMARY}"
    fi

    # 10. Exit non-zero only for a cost-cap stop (3), harness errors (4), another runner failure, a grading failure, a missing
    #     summary or an infrastructure failure (1), never for scores.
    if [ "${run_rc}" -ne 0 ]; then
      exit "${run_rc}"
    fi
    if [ "${grade_rc}" -ne 0 ]; then
      echo "live tier: grading failed (exit ${grade_rc}), so no scores were written" >&2
      exit 1
    fi
    if [ ! -f "${run_dir}/summary.json" ]; then
      echo "live tier: the run finished but ${run_dir}/summary.json is missing" >&2
      exit 1
    fi
    infrastructure="$(uv run --project python python -c 'import json, sys; print(json.load(open(sys.argv[1]))["counts"]["infrastructure_failure"])' "${run_dir}/summary.json")"
    if [ "${infrastructure}" -gt 0 ]; then
      echo "live tier: ${infrastructure} case(s) ended in an infrastructure failure" >&2
      exit 1
    fi

# Keyless replay (D-11, D-12, D-53, D-55). None of the four recipes below uses the provider-key wrapper or secretspec, and none
# starts a paid run: the Api runs in replay mode over committed fixtures with both provider-key variables unset, and every
# command it serves runs with them unset too. The ephemeral CARIMBO_EVAL_API_KEY is the eval endpoint's own key, not a provider key.

# Run a command against the Api in replay mode over a fixtures directory, then stop the Api (private, used by the replay recipes).
# Refuses unless the fixtures directory exists, nothing else answers on 127.0.0.1:5080 and the Api logs `model gateway: replay-only`.
# With REPLAY_WITH_TOOLS=1 (a decision report) it also builds and starts the Tools host on 127.0.0.1:5090 over data/decision, refuses if
# that port already answers, points the Api at it and stops it in the same trap: the tool results are inputs of the cache keys.
[arg('fixtures', pattern='[A-Za-z0-9][A-Za-z0-9._/-]*')]
[positional-arguments]
_with-replay-api fixtures +cmd:
    #!/usr/bin/env bash
    set -euo pipefail
    fixtures="$1"
    shift
    base_url="http://127.0.0.1:5080"
    tools_url="http://127.0.0.1:5090"
    with_tools=0
    if [ "${REPLAY_WITH_TOOLS:-0}" = "1" ]; then
      with_tools=1
    fi

    # 1. The fixtures directory must exist; the Api reads it and never writes to it.
    if [ ! -d "${fixtures}" ]; then
      echo "fixtures directory ${fixtures} does not exist: publish the run first (carimbo-evals publish)" >&2
      exit 2
    fi
    fixtures_abs="$(cd "${fixtures}" && pwd)"

    # 2. Nothing else may already answer on the port(s), or the command would talk to another host.
    urls=("${base_url}")
    if [ "${with_tools}" -eq 1 ]; then
      urls+=("${tools_url}")
    fi
    for url in "${urls[@]}"; do
      if curl -fsS --max-time 2 "${url}/healthz" >/dev/null 2>&1; then
        echo "something already answers on ${url}; stop it first" >&2
        exit 2
      fi
    done

    # 3. Ephemeral eval key, valid for this run only (not a provider key).
    CARIMBO_EVAL_API_KEY="$(env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY uv run --project python python -c 'import secrets; print(secrets.token_urlsafe(32))')"
    export CARIMBO_EVAL_API_KEY

    # 4. Build the Api (and the Tools host for a decision report), start them with no provider key, and stop them however this script exits.
    work_dir="$(mktemp -d)"
    tools_pid=""
    api_pid=""
    stop_hosts() {
      for pid in "${api_pid}" "${tools_pid}"; do
        if [ -n "${pid}" ] && kill -0 "${pid}" 2>/dev/null; then
          kill "${pid}" 2>/dev/null || true
          wait "${pid}" 2>/dev/null || true
        fi
      done
      api_pid=""
      tools_pid=""
    }
    cleanup() { stop_hosts; rm -rf "${work_dir}"; }
    trap cleanup EXIT
    dotnet build dotnet/src/Carimbo.Api -c Release --nologo -v q -o "${work_dir}/api"
    tools_env=()
    if [ "${with_tools}" -eq 1 ]; then
      dotnet build dotnet/src/Carimbo.Tools -c Release --nologo -v q -o "${work_dir}/tools"
      env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY \
        ASPNETCORE_ENVIRONMENT=Development DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 \
        Tools__CasesDirectory="${PWD}/data/decision" \
        dotnet "${work_dir}/tools/Carimbo.Tools.dll" --urls "${tools_url}" >"${work_dir}/tools.log" 2>&1 &
      tools_pid=$!
      tools_env=(Agent__ToolsUrl="${tools_url}/mcp")
    fi
    env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY \
      ASPNETCORE_ENVIRONMENT=Development DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 \
      Llm__Replay=true \
      Llm__Cache__Directory="${fixtures_abs}" \
      ${tools_env[@]+"${tools_env[@]}"} \
      dotnet "${work_dir}/api/Carimbo.Api.dll" --urls "${base_url}" >"${work_dir}/api.log" 2>&1 &
    api_pid=$!

    # 5. Wait for /healthz on each host, at most 120 s.
    wait_healthy() {
      local name="$1" url="$2" pid="$3" log="$4" healthy=0
      for _ in $(seq 1 240); do
        if ! kill -0 "${pid}" 2>/dev/null; then
          echo "the ${name} exited early; log:" >&2
          tail -n 30 "${log}" >&2
          exit 1
        fi
        if curl -fsS --max-time 2 "${url}/healthz" >/dev/null 2>&1; then
          healthy=1
          break
        fi
        sleep 0.5
      done
      if [ "${healthy}" -ne 1 ]; then
        echo "the ${name} was not healthy after 120 s; log:" >&2
        tail -n 30 "${log}" >&2
        exit 1
      fi
    }
    if [ "${with_tools}" -eq 1 ]; then
      wait_healthy "Tools host" "${tools_url}" "${tools_pid}" "${work_dir}/tools.log"
    fi
    wait_healthy "Api" "${base_url}" "${api_pid}" "${work_dir}/api.log"

    # 6. Refuse to continue unless the Api says it is replay-only.
    grep -m1 'model gateway' "${work_dir}/api.log" || true
    if ! grep -q 'model gateway: replay-only' "${work_dir}/api.log"; then
      echo "the Api did not start in replay-only mode; refusing to continue" >&2
      exit 2
    fi

    # 7. Run the command with no provider key, then let the trap stop the Api. Its exit code is ours.
    cmd_rc=0
    env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY "$@" || cmd_rc=$?
    exit "${cmd_rc}"

# Keyless: replay one published run (evals/reports/REPORT) from its fixtures, then compare its scores with the published ones.
# Exit 0 only when they are equal. REPORT is the directory name under evals/reports.
# A decision report (summary_version decision-summary-1) is replayed over data/decision with the Tools host behind the Api as well.
[arg('report', pattern='[A-Za-z0-9][A-Za-z0-9._-]*')]
[positional-arguments]
replay report:
    #!/usr/bin/env bash
    set -euo pipefail
    report="$1"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    summary="evals/reports/${report}/summary.json"
    if [ ! -f "${summary}" ]; then
      echo "${summary} not found: REPORT is a directory name under evals/reports" >&2
      exit 2
    fi
    version="$(uv run --project python python -c 'import json, sys; print(json.load(open(sys.argv[1])).get("summary_version", ""))' "${summary}")"
    if [ "${version}" = "decision-summary-1" ]; then
      REPLAY_WITH_TOOLS=1 exec "${just_cmd[@]}" _with-replay-api "evals/fixtures/${report}" uv run --project python carimbo-evals replay --report "evals/reports/${report}" --cases data/decision
    fi
    exec "${just_cmd[@]}" _with-replay-api "evals/fixtures/${report}" uv run --project python carimbo-evals replay --report "evals/reports/${report}" --cases data/dataset

# Keyless: count the recorded requests the current pipeline would re-ask, counts only (D-67). REPORT is the directory name under evals/reports.
# One line of counts, no case id and no score; nothing is written under evals/.
[arg('report', pattern='[A-Za-z0-9][A-Za-z0-9._-]*')]
[positional-arguments]
count-misses report:
    "{{ just_executable() }}" --justfile "{{ justfile() }}" _with-replay-api "evals/fixtures/$1" uv run --project python carimbo-evals count-misses --report "evals/reports/$1" --cases data/dataset

# Keyless: replay every published run under evals/reports, one result line per run and a final count. Non-zero if any run did not match.
# Not a CI step: a deliberate request change would force re-recording the published runs (D-55).
replay-all:
    #!/usr/bin/env bash
    set -euo pipefail
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    shopt -s nullglob
    reports=(evals/reports/*/)
    if [ "${#reports[@]}" -eq 0 ]; then
      echo "replay-all: no published run under evals/reports"
      exit 0
    fi
    total=0
    failed=0
    for dir in "${reports[@]}"; do
      name="$(basename "${dir}")"
      total=$((total + 1))
      rc=0
      "${just_cmd[@]}" replay "${name}" || rc=$?
      if [ "${rc}" -eq 0 ]; then
        echo "replay-all: ${name}: match"
      else
        echo "replay-all: ${name}: did not match (exit ${rc})"
        failed=$((failed + 1))
      fi
    done
    echo "replay-all: ${total} run(s), ${failed} did not match"
    [ "${failed}" -eq 0 ]

# The CI gate, keyless: replay the CI subset from the fixtures the baseline names, then `gate check` it against evals/gate/ci-subset.json.
# `replay-gate update` instead rewrites the baseline's metrics from the replay: do it after an intended change and commit the file in the same PR.
# There is no waiver, label or skip: a cache miss, an incomplete replay or any difference fails.
[arg('mode', pattern='check|update')]
[positional-arguments]
replay-gate mode="check":
    #!/usr/bin/env bash
    set -euo pipefail
    mode="$1"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    baseline="evals/gate/ci-subset.json"
    case "${mode}" in
      check|update) ;;
      *)
        echo "replay-gate: the mode must be check or update, not '${mode}'" >&2
        exit 2
        ;;
    esac
    if [ ! -f "${baseline}" ]; then
      echo "replay-gate: ${baseline} is missing; create it with carimbo-evals gate init (see AGENTS.md)" >&2
      exit 2
    fi
    fixtures="$(uv run --project python python -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["fixtures"])' "${baseline}")" \
      || { echo "replay-gate: cannot read the fixtures directory from ${baseline}" >&2; exit 2; }
    work_dir="$(mktemp -d)"
    trap 'rm -rf "${work_dir}"' EXIT
    "${just_cmd[@]}" _with-replay-api "${fixtures}" uv run --project python carimbo-evals replay --baseline "${baseline}" --cases data/dataset --out "${work_dir}/replay"
    gate_rc=0
    env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY uv run --project python carimbo-evals gate "${mode}" --summary "${work_dir}/replay/summary.json" --baseline "${baseline}" || gate_rc=$?
    exit "${gate_rc}"

# Live decisions: check the committed cases, start the Tools host and the Api, decide the eight cases with Claude, grade (paid, capped per run).
# The first argument is the cost cap in USD; the second is the cache mode, recorded under .cache/llm: read_write (default)
# answers from the cache and stores misses, read_only replays the last recorded answers with zero model calls and needs no
# provider key (replay-only Api, both key variables unset, CARIMBO_REPLAY_CACHE_DIR for another directory; the Tools host
# still runs, because tool definitions and results are cache-key inputs), refresh calls the model again and records the
# new answers, off bypasses the cache for this run. The optional third argument is the model id sent with every request
# (default: the host's); `CARIMBO_REPLAY_CACHE_DIR=evals/fixtures/NAME just decisions 1.00 read_only MODEL` replays a published decision run.
# The optional fourth argument is the reserve in USD, the assumed cost of the next case before any has been seen (default 0.25,
# the runner's own): the runner dispatches a case only while spent + assumed + reserve is within the cap, so a cap below the
# reserve stops before the first case, and a small cap needs a small reserve, e.g. `just decisions 0.20 read_write claude-haiku-5-5 0.03`.
# Every argument reaches the script as a positional parameter ($1 to $4), never interpolated into its text, and just checks each
# against its pattern before the script runs. They are forwarded quoted so an empty MODEL keeps RESERVE in its place.
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('cache_mode', pattern='off|read_write|read_only|refresh')]
[arg('model', pattern='[A-Za-z0-9._-]*')]
[arg('reserve', pattern='[0-9]+(\.[0-9]+)?')]
[positional-arguments]
decisions max_cost="1.00" cache_mode="read_write" model="" reserve="0.25":
    #!/usr/bin/env bash
    set -euo pipefail
    max_cost="$1"
    cache_mode="$2"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    if [ "${cache_mode}" = "read_only" ]; then
      exec "${just_cmd[@]}" _decisions-run "${max_cost}" "${cache_mode}" "$3" "$4"
    fi
    exec "${just_cmd[@]}" _with-provider-key "${just_cmd[@]}" _decisions-run "${max_cost}" "${cache_mode}" "$3" "$4"

# The decisions steps. In read_only no key is needed; in the other modes it runs inside _with-provider-key, so the key is already in the environment.
# MODEL has a default so the argument is never missing; when it is non-empty, `--model` carries it.
# RESERVE always reaches the runner as `--reserve-usd`, so the approved reserve is the one in force (no silent default).
# The arguments are read from $1 to $4, so the checks below run on the value before anything uses it.
[arg('max_cost', pattern='[0-9]+(\.[0-9]+)?')]
[arg('cache_mode', pattern='off|read_write|read_only|refresh')]
[arg('model', pattern='[A-Za-z0-9._-]*')]
[arg('reserve', pattern='[0-9]+(\.[0-9]+)?')]
[positional-arguments]
_decisions-run max_cost cache_mode model="" reserve="0.25":
    #!/usr/bin/env bash
    set -euo pipefail
    max_cost="$1"
    cache_mode="$2"
    just_cmd=("{{ just_executable() }}" --justfile "{{ justfile() }}")
    api_url="http://127.0.0.1:5080"
    tools_url="http://127.0.0.1:5090"

    # 0a. The reserve is a plain decimal amount no larger than the cap: the runner would otherwise stop before the first
    #     case (a cap stop that spent nothing), and the hosts would already be built and running.
    reserve="$4"
    if ! [[ "${reserve}" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
      echo "reserve ${reserve} is not a decimal amount (for example 0.03)" >&2
      exit 2
    fi
    if ! awk -v reserve="${reserve}" -v cap="${max_cost}" 'BEGIN { exit !(reserve + 0 <= cap + 0) }'; then
      echo "reserve ${reserve} is above the cost cap ${max_cost}: the run would stop before the first case; lower the reserve or raise the cap" >&2
      exit 2
    fi

    # 0. An optional model id for every request (it must be priced by the endpoint); a replay passes the recorded one.
    model="$3"
    model_args=()
    if [ -n "${model}" ]; then
      if ! [[ "${model}" =~ ^[A-Za-z0-9._-]+$ ]]; then
        echo "model ${model} is not a model id (letters, digits, . _ -)" >&2
        exit 2
      fi
      model_args=(--model "${model}")
    fi

    # 1. read_only replays recorded answers and needs no provider key (D-12): the Api and the client run with both key
    #    variables unset and the Api in replay-only mode, over the directory CARIMBO_REPLAY_CACHE_DIR names (default .cache/llm).
    #    Every other mode keeps the provider-key check and .cache/llm.
    cache_dir="${PWD}/.cache/llm"
    key_env=(env)
    replay_env=()
    if [ "${cache_mode}" = "read_only" ]; then
      cache_dir="${CARIMBO_REPLAY_CACHE_DIR:-${cache_dir}}"
      key_env=(env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY)
      replay_env=(Llm__Replay=true)
    elif [ -z "${CARIMBO_ANTHROPIC_API_KEY:-}" ] && [ -z "${ANTHROPIC_API_KEY:-}" ]; then
      echo "provider key unset: export CARIMBO_ANTHROPIC_API_KEY (fallback ANTHROPIC_API_KEY), or store it with: secretspec set CARIMBO_ANTHROPIC_API_KEY" >&2
      exit 2
    fi

    # 2. Ephemeral eval key, valid for this run only (not a provider key).
    CARIMBO_EVAL_API_KEY="$("${key_env[@]}" uv run --project python python -c 'import secrets; print(secrets.token_urlsafe(32))')"
    export CARIMBO_EVAL_API_KEY

    # 3. The committed cases are the inputs.
    "${just_cmd[@]}" decision-cases-check

    # 4. Build both hosts, start them in the background on loopback, and stop them however this script exits.
    for url in "${tools_url}" "${api_url}"; do
      if curl -fsS --max-time 2 "${url}/healthz" >/dev/null 2>&1; then
        echo "something already answers on ${url}; stop it first" >&2
        exit 2
      fi
    done
    work_dir="$(mktemp -d)"
    tools_pid=""
    api_pid=""
    stop_hosts() {
      for pid in "${api_pid}" "${tools_pid}"; do
        if [ -n "${pid}" ] && kill -0 "${pid}" 2>/dev/null; then
          kill "${pid}" 2>/dev/null || true
          wait "${pid}" 2>/dev/null || true
        fi
      done
      api_pid=""
      tools_pid=""
    }
    cleanup() { stop_hosts; rm -rf "${work_dir}"; }
    trap cleanup EXIT
    dotnet build dotnet/src/Carimbo.Tools -c Release --nologo -v q -o "${work_dir}/tools"
    dotnet build dotnet/src/Carimbo.Api -c Release --nologo -v q -o "${work_dir}/api"
    "${key_env[@]}" ASPNETCORE_ENVIRONMENT=Development DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 \
      Tools__CasesDirectory="${PWD}/data/decision" \
      dotnet "${work_dir}/tools/Carimbo.Tools.dll" --urls "${tools_url}" >"${work_dir}/tools.log" 2>&1 &
    tools_pid=$!
    "${key_env[@]}" ASPNETCORE_ENVIRONMENT=Development DOTNET_NOLOGO=1 DOTNET_CLI_TELEMETRY_OPTOUT=1 \
      ${replay_env[@]+"${replay_env[@]}"} \
      Llm__Cache__Directory="${cache_dir}" \
      Agent__ToolsUrl="${tools_url}/mcp" \
      dotnet "${work_dir}/api/Carimbo.Api.dll" --urls "${api_url}" >"${work_dir}/api.log" 2>&1 &
    api_pid=$!

    # 5. Wait for /healthz on both hosts, at most 120 s each.
    wait_healthy() {
      local name="$1" url="$2" pid="$3" log="$4" healthy=0
      for _ in $(seq 1 240); do
        if ! kill -0 "${pid}" 2>/dev/null; then
          echo "the ${name} exited early; log:" >&2
          tail -n 30 "${log}" >&2
          exit 1
        fi
        if curl -fsS --max-time 2 "${url}/healthz" >/dev/null 2>&1; then
          healthy=1
          break
        fi
        sleep 0.5
      done
      if [ "${healthy}" -ne 1 ]; then
        echo "the ${name} was not healthy after 120 s; log:" >&2
        tail -n 30 "${log}" >&2
        exit 1
      fi
    }
    wait_healthy "Tools host" "${tools_url}" "${tools_pid}" "${work_dir}/tools.log"
    wait_healthy "Api" "${api_url}" "${api_pid}" "${work_dir}/api.log"
    grep -m1 'model gateway' "${work_dir}/api.log" || true
    if [ "${cache_mode}" = "read_only" ] && ! grep -q 'model gateway: replay-only' "${work_dir}/api.log"; then
      echo "the Api did not start in replay-only mode; refusing to continue" >&2
      exit 2
    fi

    # 6. Run the cases, stop both hosts, then grade whatever was recorded.
    run_dir="evals/runs/decisions-$(date -u +%Y%m%dT%H%M%SZ)"
    run_rc=0
    "${key_env[@]}" uv run --project python carimbo-evals decisions --cases data/decision --out "${run_dir}" \
      --max-cost-usd "${max_cost}" --reserve-usd "${reserve}" --cache-mode "${cache_mode}" ${model_args[@]+"${model_args[@]}"} || run_rc=$?
    stop_hosts
    grade_rc=0
    if [ -f "${run_dir}/cases.jsonl" ]; then
      "${key_env[@]}" uv run --project python carimbo-evals grade-decisions --run "${run_dir}" --cases data/decision || grade_rc=$?
    fi

    # 7. Where to read the result.
    echo "summary: ${run_dir}/summary.md"
    if [ -n "${OTEL_EXPORTER_OTLP_ENDPOINT:-}" ]; then
      echo "traces: http://localhost:16686/search?service=carimbo-api"
    fi
    if [ "${run_rc}" -ne 0 ]; then
      exit "${run_rc}"
    fi
    exit "${grade_rc}"
