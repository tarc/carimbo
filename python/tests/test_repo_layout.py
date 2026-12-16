"""Static checks for the agent files, the justfile recipes and the CI workflow shape.

Text-only on purpose, except compose.yaml, which is parsed with ``yaml.safe_load`` so that every
published port is checked in whatever syntax it is written: these files are contracts between the
repo and its readers (humans, Claude Code, OpenCode, GitHub Actions), and drift between them is
silent.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]

# The justfile must never echo a provider key. Same pattern as the task's acceptance criterion.
KEY_ECHO = re.compile(r"(echo|printf)[^#]*\$\{?(CARIMBO_)?ANTHROPIC_API_KEY")
# A recipe header at column 0: `name params:`. `name := value` and `set ...` lines do not match.
RECIPE_HEADER = re.compile(r"^(?P<name>[A-Za-z_][A-Za-z0-9_-]*)(?:\s+[^:\n]*?)?\s*:(?!=)")
JUST_TOKEN = re.compile(r"(?<![\w-])just\s+(?P<name>[A-Za-z_][A-Za-z0-9_-]*)")
CODE_SPAN = re.compile(r"`([^`\n]+)`")
SHELL_LINE = re.compile(r"^\s*(?P<command>just\s+.+)$", flags=re.MULTILINE)


def _read(relative: str) -> str:
    return (REPO_ROOT / relative).read_text(encoding="utf-8")


SPLIT_ARGUMENT = re.compile(r"--split(?:=|\s+)(?P<value>\S+)")


def _test_split_leaks(text: str) -> list[str]:
    """What in a justfile could point a live run at the held-out test split (IN-03, D-49).

    Any ``--allow-test-split`` is a leak, and so is a ``--split`` whose value is anything but a
    literal ``dev``: a quoted ``"test"``, a recipe parameter or a shell variable all fail.
    """
    leaks = ["--allow-test-split"] if "--allow-test-split" in text else []
    for match in SPLIT_ARGUMENT.finditer(text):
        if match["value"] != "dev":
            leaks.append(match.group(0))
    return leaks


def test_the_test_split_leak_check_catches_every_spelling() -> None:
    assert _test_split_leaks("run --cases data/dataset --split dev --out x") == []
    assert _test_split_leaks("run --split dev") == []
    for leaking in (
        "run --split test",
        'run --split "test"',
        "run --split 'test'",
        "run --split={{ split }}",
        "run --split {{ split }}",
        "run --split ${split}",
        "run --split=test",
        "run --split dev --allow-test-split",
        "run --allow-test-split",
    ):
        assert _test_split_leaks(leaking), leaking


# read_only replays the directory CARIMBO_REPLAY_CACHE_DIR names, default .cache/llm (D-12).
REPLAY_DIR_OVERRIDE = 'cache_dir="${CARIMBO_REPLAY_CACHE_DIR:-${cache_dir}}"'
UNSET_KEYS = "env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY"


def _recipes() -> dict[str, list[str]]:
    """Recipe name to its body lines (the indented lines after the header)."""
    recipes: dict[str, list[str]] = {}
    current: str | None = None
    for line in _read("justfile").splitlines():
        if line.startswith(("#", "[")):
            continue
        if line and not line[0].isspace():
            match = RECIPE_HEADER.match(line)
            current = match["name"] if match else None
            if current is not None:
                recipes[current] = []
        elif current is not None:
            recipes[current].append(line)
    return recipes


def _just_mentions(text: str) -> list[str]:
    """Recipe names after ``just`` inside inline code spans and on command lines of code blocks."""
    commands = CODE_SPAN.findall(text) + [m["command"] for m in SHELL_LINE.finditer(text)]
    return [m["name"] for command in commands for m in JUST_TOKEN.finditer(command)]


def _section(text: str, heading: str) -> str:
    """Text between ``heading`` and the next level-2 heading."""
    start = text.index(heading) + len(heading)
    following = re.search(r"^## ", text[start:], flags=re.MULTILINE)
    return text[start : start + following.start()] if following else text[start:]


def test_agents_md_is_canonical_and_self_sufficient() -> None:
    agents = _read("AGENTS.md")
    for heading in ("## Commands", "## Conventions", "## Secrets and live calls"):
        assert heading in agents, f"AGENTS.md lacks {heading}"


def test_claude_md_only_imports_agents_md() -> None:
    assert _read("CLAUDE.md") == "@AGENTS.md\n"
    assert (REPO_ROOT / ".claude" / "CLAUDE.md").is_file()


def test_every_documented_just_recipe_exists() -> None:
    defined = set(_recipes())
    assert {"dotnet-check", "py-check", "check", "skeleton", "_with-provider-key"} <= defined
    for name in ("AGENTS.md", "README.md"):
        for recipe in _just_mentions(_read(name)):
            assert recipe in defined, f"{name} mentions `just {recipe}`, which is not a recipe"


def test_secretspec_procedure_is_documented() -> None:
    secrets = _section(_read("AGENTS.md"), "## Secrets and live calls")
    for needle in (
        "secretspec config global init",
        "secretspec set CARIMBO_ANTHROPIC_API_KEY",
        "secretspec run -- claude --continue",
        "SECRETSPEC_REASON",
        "optional",
    ):
        assert needle in secrets, f"AGENTS.md secrets section lacks {needle!r}"
    readme = _read("README.md")
    for needle in (
        "secretspec config global init",
        "secretspec set CARIMBO_ANTHROPIC_API_KEY",
        "secretspec run -- claude --continue",
    ):
        assert needle in readme, f"README.md lacks {needle!r}"


def test_secretspec_toml_declares_an_optional_key_and_the_development_profile() -> None:
    declared = tomllib.loads(_read("secretspec.toml"))
    profiles = declared["profiles"]
    # A required key would block `secretspec run` for anyone without one.
    assert profiles["default"]["CARIMBO_ANTHROPIC_API_KEY"]["required"] is False
    # `secretspec config global init` selects `development`; an undeclared profile fails to run.
    assert "development" in profiles


def test_live_recipes_resolve_the_key_through_secretspec_and_never_echo_it() -> None:
    justfile = _read("justfile")
    assert "secretspec run" in justfile
    assert "SECRETSPEC_REASON" in justfile
    echoing = [line for line in justfile.splitlines() if KEY_ECHO.search(line)]
    assert echoing == []
    recipes = _recipes()
    for live in (
        "spike-live",
        "schema-probe",
        "agent-probe",
        "model-probe",
        "skeleton",
        "decisions",
        "dev-split",
        "eval-run",
        "live-ci",
    ):
        assert any("_with-provider-key" in line for line in recipes[live]), live


def test_schema_check_regenerates_before_it_diffs() -> None:
    body = _recipes()["schema-check"]
    regenerate = next(i for i, line in enumerate(body) if re.search(r"\bschema\s*$", line))
    diff = next(i for i, line in enumerate(body) if "git diff --exit-code" in line)
    assert regenerate < diff
    assert "git diff --exit-code HEAD -- schema python/src/carimbo_models" in body[diff]
    untracked = next(
        i
        for i, line in enumerate(body)
        if "git ls-files --others --exclude-standard -- schema python/src/carimbo_models" in line
    )
    assert regenerate < untracked


def test_ci_workflow_is_fork_safe_and_unfiltered() -> None:
    ci = _read(".github/workflows/ci.yml")
    assert "pull_request:" in ci
    for forbidden in ("pull_request_target", "secrets.", "paths:", "paths-ignore:"):
        assert forbidden not in ci, f"ci.yml contains {forbidden!r}"
    assert "contents: read" in ci
    assert "just dotnet-check" in ci
    assert "just py-check" in ci
    # One job owns regeneration, so two jobs never race on the generated files.
    assert ci.count("just schema-check") == 1


def test_ci_steps_after_setup_are_just_recipes() -> None:
    ci = _read(".github/workflows/ci.yml")
    defined = set(_recipes())
    run_lines = re.findall(r"^\s*-\s+run:\s*(.+)$", ci, flags=re.MULTILINE)
    assert run_lines, "ci.yml has no run steps"
    for command in run_lines:
        match = re.fullmatch(r"just (?P<name>[A-Za-z_][A-Za-z0-9_-]*)", command.strip())
        assert match, f"CI runs {command!r}, which is not a bare just recipe"
        assert match["name"] in defined


def test_contract_job_runs_the_replay_gate_once_after_e2e() -> None:
    ci = _read(".github/workflows/ci.yml")
    match = re.search(r"^  contract:\n(?P<body>(?:    .*\n|\n)*)", ci, flags=re.MULTILINE)
    assert match, "ci.yml has no contract job"
    run_lines = re.findall(r"^\s*-\s+run:\s*(.+)$", match["body"], flags=re.MULTILINE)
    steps = [command.strip() for command in run_lines]
    assert steps.count("just replay-gate") == 1, steps
    assert steps.index("just e2e") < steps.index("just replay-gate")
    # The gate is a step of the existing job (A4), so the required check names stay as they are.
    jobs = re.findall(r"^  ([a-z]+):\n    runs-on:", ci, flags=re.MULTILINE)
    assert jobs == ["dotnet", "python", "contract"]
    assert "just replay-gate" not in ci.replace(match["body"], "")


LIVE_MODELS = ("claude-haiku-5-5",)
# D-63: the 20-case subset on Sonnet 5.5 costs more than the US$0.25 ceiling (reserve US$0.18),
# so the live tier does not offer it; an input that can only end in a cost-cap stop is not offered.
UNOFFERED_LIVE_MODELS = ("claude-sonnet-5-5",)


def test_live_workflow_runs_on_manual_dispatch_only_in_the_live_eval_environment() -> None:
    # D-57, T-06-43, T-06-47: only manual dispatch reaches the key, and no input reaches the split.
    live = _read(".github/workflows/live-eval.yml")
    assert "workflow_dispatch:" in live
    for forbidden in ("pull_request", "push:", "schedule:", "pull_request_target"):
        assert forbidden not in live, f"live-eval.yml contains {forbidden!r}"
    for required in ("environment: live-eval", "contents: read", "persist-credentials: false"):
        assert required in live, f"live-eval.yml lacks {required!r}"
    assert "split" not in live.lower(), "live-eval.yml names a split"
    assert not re.search(r"^\s+split:", live, flags=re.MULTILINE)
    assert "cancel-in-progress: false" in live
    assert "group: live-eval" in live
    # The choice the workflow offers is the list the recipe accepts.
    for model in LIVE_MODELS:
        assert f"- {model}" in live, model
        assert model in "\n".join(_recipes()["live-ci"]), model
    for model in UNOFFERED_LIVE_MODELS:
        assert model not in live, f"live-eval.yml offers {model}"
        assert model not in "\n".join(_recipes()["live-ci"]), f"live-ci accepts {model}"
        assert model not in "\n".join(_recipes()["_live-ci-run"]), f"_live-ci-run accepts {model}"


def test_live_workflow_passes_the_secret_and_inputs_only_through_env() -> None:
    # T-06-44: an expression in a run: line is parsed as shell, so every ${{ sits on an env value.
    live = _read(".github/workflows/live-eval.yml")
    expression_lines = [line for line in live.splitlines() if "${{" in line]
    assert expression_lines
    for line in expression_lines:
        assert re.fullmatch(r"\s+[A-Z][A-Z_]*: \$\{\{ [a-z_.A-Z]+ \}\}", line), (
            f"an expression outside an env value: {line!r}"
        )
    assert live.count("secrets.") == 1
    assert "CARIMBO_ANTHROPIC_API_KEY: ${{ secrets.CARIMBO_ANTHROPIC_API_KEY }}" in live
    assert "LIVE_MODEL: ${{ inputs.model }}" in live
    assert "LIVE_MAX_COST_USD: ${{ inputs.max_cost_usd }}" in live
    defined = set(_recipes())
    run_lines = re.findall(r"^\s*(?:-\s+)?run:\s*(.+)$", live, flags=re.MULTILINE)
    assert run_lines == ["just live-ci"], run_lines
    for command in run_lines:
        match = re.fullmatch(r"just (?P<name>[A-Za-z_][A-Za-z0-9_-]*)", command.strip())
        assert match and match["name"] in defined, command
    # The key is bound to the one step that runs the recipe, nowhere else.
    step = live[live.index("- name: Live tier") :]
    assert step.index("CARIMBO_ANTHROPIC_API_KEY") < step.index("run: just live-ci")
    assert live.index("CARIMBO_ANTHROPIC_API_KEY") > live.index("- name: Live tier")


def test_live_ci_validates_its_inputs_before_the_key_and_fixes_the_run_arguments() -> None:
    recipes = _recipes()
    entry = "\n".join(recipes["live-ci"])
    assert entry.index("LIVE_MODEL") < entry.index("_with-provider-key")
    assert entry.index("LIVE_MAX_COST_USD") < entry.index("_with-provider-key")
    assert "carimbo-evals run" not in entry
    assert "Decimal" in entry
    body = "\n".join(recipes["_live-ci-run"])
    for needle in (
        "--split dev --ci-subset",
        "--max-tokens 32000",
        "--cache-mode off",
        "--max-cost-usd",
        "--reserve-usd",
        "Llm__Cache__Mode=off",
        "GITHUB_STEP_SUMMARY",
        "ci-subset.json",
    ):
        assert needle in body, f"_live-ci-run lacks {needle!r}"
    assert _test_split_leaks(_read("justfile")) == []


def test_live_ci_fails_when_grading_fails_or_no_summary_is_written() -> None:
    # WR-04: a swallowed grading failure left a green job with no scores.
    body = "\n".join(_recipes()["_live-ci-run"])
    grade_lines = [line for line in body.splitlines() if "carimbo-evals grade" in line]
    assert len(grade_lines) == 1, grade_lines
    assert "|| true" not in grade_lines[0]
    assert "grade_rc=$?" in grade_lines[0]
    gate = body[body.index('if [ "${grade_rc}" -ne 0 ]') :]
    assert gate.index("exit 1") < gate.index('[ ! -f "${run_dir}/summary.json" ]')
    assert '[ ! -f "${run_dir}/summary.json" ]' in gate
    # The summary and compare output are written before the recipe can exit on either.
    assert body.index("GITHUB_STEP_SUMMARY") < body.index('if [ "${grade_rc}" -ne 0 ]')


def test_ci_workflow_still_holds_no_secret_next_to_the_live_tier() -> None:
    assert "secrets." not in _read(".github/workflows/ci.yml")


def test_docs_name_the_live_tier_and_narrow_the_no_key_rule() -> None:
    agents = _read("AGENTS.md")
    secrets = _section(agents, "## Secrets and live calls")
    # The blanket rule is narrowed to pull-request CI; the live tier's environment is named instead.
    assert not re.search(r"(?<!PR )CI uses no provider key", secrets)
    assert "PR CI uses no provider key" in secrets
    assert "live-eval" in secrets and "just live-ci" in secrets
    for name in ("README.md", "AGENTS.md"):
        assert re.search(r"just live-ci(?![-\w])", _read(name)), f"{name} lacks `just live-ci`"


def test_global_json_selects_mtp_and_packages_are_pinned_exactly() -> None:
    assert "Microsoft.Testing.Platform" in _read("global.json")
    props = _read("dotnet/Directory.Packages.props")
    versions = re.findall(r'<PackageVersion\b[^>]*\bVersion="([^"]*)"', props)
    assert versions, "no PackageVersion entries found"
    for version in versions:
        assert not any(ch in version for ch in "*[("), f"floating package version {version!r}"


def test_skeleton_carries_the_repair_budget_to_the_api_by_configuration() -> None:
    justfile = _read("justfile")
    skeleton = r'^skeleton max_cost="1\.00" max_repairs="2" cache_mode="read_write":'
    run = r"^_skeleton-run max_cost max_repairs cache_mode:"
    assert re.search(skeleton, justfile, flags=re.MULTILINE)
    assert re.search(run, justfile, flags=re.MULTILINE)
    assert justfile.count('Extraction__MaxRepairs="${max_repairs}"') == 1
    for name in ("README.md", "AGENTS.md"):
        assert "just skeleton 1.00 0" in _read(name), f"{name} lacks the repair-disabled command"


def test_skeleton_pins_the_cache_directory_and_passes_the_cache_mode() -> None:
    body = "\n".join(_recipes()["_skeleton-run"])
    assert body.count('cache_dir="${PWD}/.cache/llm"') == 1
    assert body.count('Llm__Cache__Directory="${cache_dir}"') == 1
    assert REPLAY_DIR_OVERRIDE in body
    assert body.count('--cache-mode "${cache_mode}"') == 1
    for name in ("README.md", "AGENTS.md"):
        assert "just skeleton 1.00 2 read_only" in _read(name), f"{name} lacks the replay command"


def test_decisions_recipe_takes_a_cap_and_a_cache_mode_and_starts_the_tools_host() -> None:
    justfile = _read("justfile")
    decisions = r'^decisions max_cost="1\.00" cache_mode="read_write" model="" reserve="0\.25":'
    run = r'^_decisions-run max_cost cache_mode model="" reserve="0\.25":'

    assert re.search(decisions, justfile, flags=re.MULTILINE)
    assert re.search(run, justfile, flags=re.MULTILINE)
    recipes = _recipes()
    assert any("_decisions-run" in line for line in recipes["decisions"])
    body = "\n".join(recipes["_decisions-run"])
    assert body.count('--max-cost-usd "${max_cost}"') == 1
    assert body.count('--cache-mode "${cache_mode}"') == 1
    # The reserve always reaches the runner: the approved one is in force, never the 0.25 default.
    assert body.count('--reserve-usd "${reserve}"') == 1
    # The model is optional: `--model` is passed only when one is given (D-65).
    assert body.count('model_args=(--model "${model}")') == 1
    assert body.count('"${model_args[@]}"') == 1
    assert body.count('cache_dir="${PWD}/.cache/llm"') == 1
    assert body.count('Llm__Cache__Directory="${cache_dir}"') == 1
    assert REPLAY_DIR_OVERRIDE in body
    assert "Agent__ToolsUrl=" in body
    assert "Tools__CasesDirectory=" in body
    assert "carimbo-evals grade-decisions" in body
    for name in ("README.md", "AGENTS.md"):
        assert "just decisions 1.00 read_only" in _read(name), f"{name} lacks the replay command"
        assert "just decisions 0.20 read_write claude-haiku-5-5 0.03" in _read(name), name


def test_decisions_recipe_forwards_the_reserve_after_an_optional_model() -> None:
    # An empty MODEL must not shift RESERVE into its place: the public recipe passes both quoted,
    # as the positional arguments $3 and $4 (IN-04), not as text just interpolates into the script.
    recipes = _recipes()
    public = "\n".join(recipes["decisions"])
    forwarded = '_decisions-run "${max_cost}" "${cache_mode}" "$3" "$4"'
    assert public.count(forwarded) == 2, (
        "both the read_only and the keyed call forward MODEL and RESERVE quoted"
    )
    assert "{{ model }}" not in public


def test_decisions_recipes_read_model_and_reserve_as_positional_arguments() -> None:
    # IN-04: `{{ model }}` and `{{ reserve }}` were pasted into the script text before the regex
    # checks ran, so a value with a quote or a semicolon executed first. As `$3` and `$4` they are
    # data, and the checks run on them before anything uses them.
    justfile = _read("justfile")
    for name in ("decisions", "_decisions-run"):
        assert re.search(
            rf"^\[positional-arguments\]\n{name} max_cost=?", justfile, flags=re.MULTILINE
        ), f"{name} lacks [positional-arguments]"
    recipes = _recipes()
    for name in ("decisions", "_decisions-run"):
        body = "\n".join(recipes[name])
        assert "{{ model }}" not in body, name
        assert "{{ reserve }}" not in body, name
    run = "\n".join(recipes["_decisions-run"])
    assert run.count('reserve="$4"') == 1
    assert run.count('model="$3"') == 1
    # The checks come before the first use of either value.
    assert run.index('reserve="$4"') < run.index('--reserve-usd "${reserve}"')
    assert run.index("is not a model id") < run.index('model_args=(--model "${model}")')


def test_empty_array_expansions_in_the_decision_and_replay_recipes_are_set_u_safe() -> None:
    # IN-04: under `set -u`, bash before 4.4 aborts on "${empty[@]}"; the portable form is
    # ${arr[@]+"${arr[@]}"}. These arrays are empty on the default path.
    recipes = _recipes()
    for name, array in (
        ("_decisions-run", "model_args"),
        ("_decisions-run", "replay_env"),
        ("_skeleton-run", "replay_env"),
        ("_dev-split-run", "replay_env"),
        ("_with-replay-api", "tools_env"),
    ):
        body = "\n".join(recipes[name])
        portable = f'${{{array}[@]+"${{{array}[@]}}"}}'
        assert portable in body, f"{name} lacks the set -u safe form of {array}"
        bare = f'"${{{array}[@]}}"'
        assert body.count(bare) == body.count(portable), f"{name} expands {array} bare somewhere"


@pytest.mark.skipif(shutil.which("just") is None, reason="just is not on PATH")
def test_just_decisions_passes_the_reserve_in_the_order_given() -> None:
    def dry_run(*args: str) -> str:
        done = subprocess.run(
            ["just", "--dry-run", "decisions", *args],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert done.returncode == 0, done.stderr
        return done.stderr

    # MODEL and RESERVE are the positional arguments $3 and $4 (IN-04), so the dry run shows the
    # forwarding, and the refusal tests below pin which value lands in which position.
    forwarded = '_decisions-run "${max_cost}" "${cache_mode}" "$3" "$4"'
    assert forwarded in dry_run("0.20", "read_write", "claude-haiku-5-5", "0.03")
    assert forwarded in dry_run("0.20", "read_write", "", "0.03")
    assert forwarded in dry_run()


@pytest.mark.skipif(shutil.which("just") is None, reason="just is not on PATH")
@pytest.mark.parametrize(
    "args",
    [
        ("1.00", "read_only", "", "abc"),
        ("1.00", "read_only", "", "-0.03"),
        ("1.00", "read_only", "not a model", "0.25"),
        ("1.00", "read_only", "claude-haiku-5-5;", "0.25"),
    ],
)
def test_just_decisions_refuses_a_malformed_argument_before_the_recipe_runs(
    args: tuple[str, ...],
) -> None:
    # D-15: just itself refuses an argument that does not match its [arg] pattern (exit 1), so the
    # recipe body, and with it every host build, never starts. The in-body checks stay for a
    # direct call.
    done = subprocess.run(
        ["just", "decisions", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 1, f"{done.stdout}\n{done.stderr}"
    assert "does not match pattern" in done.stderr


@pytest.mark.skipif(shutil.which("just") is None, reason="just is not on PATH")
def test_just_decisions_refuses_a_reserve_above_the_cap_from_the_recipe_body() -> None:
    # A well-formed reserve above the cap passes the patterns; the body refuses it (exit 2) before
    # anything is built, so this test starts nothing and reads no key.
    done = subprocess.run(
        ["just", "decisions", "0.20", "read_only", "", "0.30"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2, f"{done.stdout}\n{done.stderr}"
    assert "above the cost cap" in done.stderr


@pytest.mark.skipif(shutil.which("just") is None, reason="just is not on PATH")
@pytest.mark.parametrize("field", ["model", "reserve"])
def test_just_decisions_never_executes_a_model_or_reserve_value(tmp_path: Path, field: str) -> None:
    # IN-04: the value is data. Before, `model="{{ model }}"` pasted it into the script, so
    # `x"; touch MARKER; "` ran the touch before the regex refused it. The refusal still comes
    # before any host is built, so this starts nothing and reads no key.
    marker = tmp_path / "marker"
    hostile = f'x"; touch {marker}; "'
    model, reserve = (hostile, "0.25") if field == "model" else ("", hostile)
    done = subprocess.run(
        ["just", "decisions", "1.00", "read_only", model, reserve],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 1, f"{done.stdout}\n{done.stderr}"
    assert "does not match pattern" in done.stderr
    assert not marker.exists()


def test_replay_dispatches_a_decision_report_to_a_replay_api_with_the_tools_host_behind_it() -> (
    None
):
    recipes = _recipes()
    replay = "\n".join(recipes["replay"])
    assert '"${version}" = "decision-summary-1"' in replay
    assert replay.count("REPLAY_WITH_TOOLS=1") == 1
    assert replay.count("--cases data/decision") == 1
    assert replay.count("--cases data/dataset") == 1
    body = "\n".join(recipes["_with-replay-api"])
    # The Tools host is started only on request, on loopback, with the cases read-only, and the Api
    # and every command it serves keep both provider-key variables unset (D-12, D-53).
    assert 'REPLAY_WITH_TOOLS:-0}" = "1"' in body
    assert 'tools_url="http://127.0.0.1:5090"' in body
    assert body.count('Tools__CasesDirectory="${PWD}/data/decision"') == 1
    assert body.count('Agent__ToolsUrl="${tools_url}/mcp"') == 1
    assert body.count("env -u CARIMBO_ANTHROPIC_API_KEY -u ANTHROPIC_API_KEY") >= 4
    assert "model gateway: replay-only" in body


# A short-syntax port passes only when its host IP is the literal 127.0.0.1, with an optional host
# port (or range), a container port (or range) and an optional protocol (D-11, D-12).
_LOOPBACK_SHORT = re.compile(r"127\.0\.0\.1:(?:\d+(?:-\d+)?)?:?\d+(?:-\d+)?(?:/(?:tcp|udp|sctp))?")


def compose_exposure_problems(compose: object) -> list[str]:
    """Every way a compose document could expose a service beyond this machine (DEBT-04, D-12).

    The Jaeger UI and the OTLP receivers have no authentication (REPO-05), so a published port
    passes only with the exact host IP ``127.0.0.1``, in short or long syntax. An unquoted port
    that YAML read as an integer (``53:53`` is 3233 in base 60) and ``network_mode: host`` are
    problems too. A document without a non-empty ``services`` mapping is one problem; a service
    without ports passes. Every bad entry of every service is reported, one problem each.
    """
    if not isinstance(compose, dict):
        return ["compose document is not a mapping"]
    services = compose.get("services")
    if not isinstance(services, dict) or not services:
        return ["compose document has no services"]
    problems: list[str] = []
    for name, service in services.items():
        if not isinstance(service, dict):
            problems.append(f"service {name!r} is not a mapping")
            continue
        if str(service.get("network_mode", "")).strip().lower() == "host":
            problems.append(f"service {name!r} uses network_mode: host")
        ports = service.get("ports") or []
        if not isinstance(ports, list):
            problems.append(f"service {name!r} ports is a {type(ports).__name__}, not a list")
            continue
        for port in ports:
            if isinstance(port, dict):
                if port.get("host_ip") != "127.0.0.1":
                    problems.append(
                        f"service {name!r} publishes {port!r} without host_ip 127.0.0.1"
                    )
            elif isinstance(port, str):
                if not _LOOPBACK_SHORT.fullmatch(port):
                    problems.append(f"service {name!r} publishes {port!r} off 127.0.0.1")
            else:
                problems.append(
                    f"service {name!r} has a port that YAML read as {type(port).__name__} "
                    f"({port!r}); quote it and bind it to 127.0.0.1"
                )
    return problems


def _published_ports(compose: object) -> list[str]:
    """The short-syntax ports as written and the long-syntax ones as host_ip:published:target."""
    if not isinstance(compose, dict):
        return []
    published: list[str] = []
    for service in (compose.get("services") or {}).values():
        for port in service.get("ports") or []:
            if isinstance(port, str):
                published.append(port)
            elif isinstance(port, dict):
                published.append(
                    f"{port.get('host_ip')}:{port.get('published')}:{port.get('target')}"
                )
    return published


def test_compose_starts_a_pinned_loopback_trace_viewer() -> None:
    compose = _read("compose.yaml")
    assert re.search(
        r"image:\s*cr\.jaegertracing\.io/jaegertracing/jaeger:2\.\d+\.\d+\s*$",
        compose,
        flags=re.MULTILINE,
    )
    assert ":latest" not in compose
    parsed = yaml.safe_load(compose)
    problems = compose_exposure_problems(parsed)
    assert problems == [], "; ".join(problems)
    mappings = _published_ports(parsed)
    assert mappings, "compose.yaml publishes no ports"
    assert any(m.startswith("127.0.0.1:16686:") for m in mappings)
    assert any(m.startswith("127.0.0.1:4317:") for m in mappings)
    readme = _read("README.md")
    assert "docker compose up -d" in readme
    assert "http://localhost:16686" in readme


# D-28: the Anthropic SDK's MaxRetries is the one retry policy for model calls. A resilience
# package, or a second handler that sends again, would multiply paid attempts to (1 + N) x (1 + M).
RESILIENCE_PACKAGES = (
    "Polly",
    "Microsoft.Extensions.Http.Resilience",
    "Microsoft.Extensions.Resilience",
    "Microsoft.Extensions.Http.Polly",
)
PACKAGE_NAME = re.compile(r'<Package(?:Version|Reference)\b[^>]*?\b(?:Include|Update)="([^"]+)"')
DELEGATING_HANDLER_CLASS = re.compile(r"\bclass\s+\w+[^{};]*?:[^{};]*\bDelegatingHandler\b")


def _dotnet_files(pattern: str) -> list[Path]:
    """Files under dotnet/ matching ``pattern``, build output (bin, obj) excluded."""
    dotnet = REPO_ROOT / "dotnet"
    return sorted(
        path
        for path in dotnet.rglob(pattern)
        if not {"bin", "obj"} & set(path.relative_to(dotnet).parts)
    )


def _delegating_handlers(source: str) -> int:
    without_comments = re.sub(r"//[^\n]*", "", source)
    return len(DELEGATING_HANDLER_CLASS.findall(without_comments))


def test_one_retry_owner_no_resilience_package_and_one_delegating_handler() -> None:
    forbidden = {name.lower() for name in RESILIENCE_PACKAGES}
    manifests = [REPO_ROOT / "dotnet" / "Directory.Packages.props", *_dotnet_files("*.csproj")]
    assert len(manifests) > 1, "no project files found under dotnet/"
    for manifest in manifests:
        for name in PACKAGE_NAME.findall(manifest.read_text(encoding="utf-8")):
            assert name.lower() not in forbidden, (
                f"{manifest.relative_to(REPO_ROOT)} references {name}: the Anthropic SDK is the "
                "only retry owner (D-28)"
            )

    handlers: list[str] = []
    for path in _dotnet_files("*.cs"):
        relative = path.relative_to(REPO_ROOT).as_posix()
        if relative.startswith("dotnet/src/"):
            count = _delegating_handlers(path.read_text(encoding="utf-8"))
            handlers.extend([relative] * count)
    assert handlers == ["dotnet/src/Carimbo.Llm/AnthropicLlmGateway.cs"], (
        "expected only the attempt counter in AnthropicLlmGateway.cs to derive from "
        f"DelegatingHandler, found {handlers}"
    )


def test_dev_split_recipe_is_capped_to_the_dev_cases() -> None:
    justfile = _read("justfile")
    assert 'dev-split max_cost="2.50" cache_mode="read_write":' in justfile
    recipes = _recipes()
    assert any("_dev-split-run" in line for line in recipes["dev-split"])
    body = "\n".join(recipes["_dev-split-run"])
    for required in (
        "--cases data/dataset --split dev",
        '--max-cost-usd "${max_cost}"',
        '--cache-mode "${cache_mode}"',
        "dataset-check",
        'cache_dir="${PWD}/.cache/llm"',
        'Llm__Cache__Directory="${cache_dir}"',
        'grade --run "${run_dir}" --cases data/dataset',
    ):
        assert body.count(required) == 1, required
    assert REPLAY_DIR_OVERRIDE in body
    assert _test_split_leaks(justfile) == []
    for name in ("README.md", "AGENTS.md"):
        assert "just dev-split 2.50 read_only" in _read(name), f"{name} lacks the replay command"


def test_model_probe_recipe_is_capped_and_writes_its_spike_doc() -> None:
    recipes = _recipes()
    body = "\n".join(recipes["model-probe"])
    assert "_with-provider-key" in body
    for required in (
        "--model-probe --budget-usd 0.25",
        "--cases data/dataset",
        "--out docs/spikes/04-haiku-55-probe.md",
    ):
        assert body.count(required) == 1, required


def test_eval_run_is_the_one_capped_recipe_that_pins_the_run_configuration() -> None:
    justfile = _read("justfile")
    assert "\neval-run model effort max_cost reserve *flags:\n" in justfile
    recipes = _recipes()
    assert any("_eval-run" in line for line in recipes["eval-run"])
    body = "\n".join(recipes["_eval-run"])
    for required in (
        'carimbo-evals run --cases data/dataset --out "${run_dir}"',
        '--model "${model}"',
        '--effort "${effort}"',
        "--prompt-version extract-003 --max-repairs 2",
        "--max-tokens 32000",
        '--max-cost-usd "${max_cost}"',
        '--reserve-usd "${reserve}"',
        "--cache-mode read_write",
        '"${@:5}"',
        "dataset-check",
        'Llm__Cache__Directory="${PWD}/.cache/llm"',
        'grade --run "${run_dir}" --cases data/dataset',
        "${EVAL_RUN_DIR:-",
    ):
        assert body.count(required) == 1, required
    # The one recipe that can reach the holdout does so only through typed trailing flags.
    assert _test_split_leaks(justfile) == []
    for name in ("README.md", "AGENTS.md"):
        text = _read(name)
        assert "just model-probe" in text, f"{name} lacks the model probe"
        assert "just eval-run" in text, f"{name} lacks eval-run"


REPLAY_RECIPES = ("_with-replay-api", "replay", "replay-all", "replay-gate")


def test_replay_recipes_are_keyless_replay_only_and_never_run_a_paid_command() -> None:
    # D-11 asks for the layout test to change with the replay recipes: these are the assertions.
    # `_test_split_leaks` and its test stay as they were on purpose. Replay selects its cases from
    # the published run or the gate baseline, never by split, so the justfile still never names
    # the held-out split and the existing scan stays exact (D-53).
    justfile = _read("justfile")
    recipes = _recipes()
    for name in REPLAY_RECIPES:
        body = "\n".join(recipes[name])
        for forbidden in ("_with-provider-key", "secretspec", "carimbo-evals run"):
            assert forbidden not in body, f"{name} contains {forbidden!r}"
    wrapper = "\n".join(recipes["_with-replay-api"])
    assert wrapper.count(UNSET_KEYS) >= 2, "both the Api and the command must run without a key"
    assert "Llm__Replay=true" in wrapper
    assert "model gateway: replay-only" in wrapper
    for name in ("replay", "replay-gate"):
        assert "carimbo-evals replay" in "\n".join(recipes[name]), name
        assert any("_with-replay-api" in line for line in recipes[name]), name
    assert 'carimbo-evals gate "${mode}"' in "\n".join(recipes["replay-gate"])
    assert re.search(r'^replay-gate mode="check":$', justfile, flags=re.MULTILINE)
    assert re.search(r"^_with-replay-api fixtures \+cmd:$", justfile, flags=re.MULTILINE)
    assert re.search(r"^replay report:$", justfile, flags=re.MULTILINE)
    assert re.search(r"^replay-all:$", justfile, flags=re.MULTILINE)
    assert _test_split_leaks(justfile) == []
    for name in ("README.md", "AGENTS.md"):
        text = _read(name)
        for command in ("just replay-gate", "just replay-gate update", "just replay-all"):
            assert command in text, f"{name} lacks `{command}`"
        assert re.search(r"just replay(?![-\w])", text), f"{name} lacks `just replay <report>`"


KEYLESS_READ_ONLY_PAIRS = (
    ("skeleton", "_skeleton-run"),
    ("dev-split", "_dev-split-run"),
    ("decisions", "_decisions-run"),
)
READ_ONLY_BRANCH = re.compile(
    r'if \[ "\$\{cache_mode\}" = "read_only" \]; then\n(?P<branch>.*?)\n\s*(?:elif|fi)\b',
    re.DOTALL,
)


def test_read_only_needs_no_key_and_every_other_mode_keeps_the_key_check_and_the_cap() -> None:
    # D-12, user decision 2026-11-13: the read_only mode of skeleton, dev-split and decisions never
    # reads a provider key; the other modes keep the key wrapper, the key check and their cap.
    recipes = _recipes()
    for public, run in KEYLESS_READ_ONLY_PAIRS:
        body = "\n".join(recipes[public])
        branch = READ_ONLY_BRANCH.search(body)
        assert branch, f"{public} has no read_only branch"
        assert "_with-provider-key" not in branch["branch"], public
        assert f'exec "${{just_cmd[@]}}" {run} ' in branch["branch"], public
        assert body.count("_with-provider-key") == 1, public
        # The wrapper call comes after the read_only branch closes, so it covers every other mode.
        assert body.index("_with-provider-key") > branch.end(), public

        run_body = "\n".join(recipes[run])
        read_only = READ_ONLY_BRANCH.search(run_body)
        assert read_only, f"{run} has no read_only branch"
        assert UNSET_KEYS in read_only["branch"], run
        assert "Llm__Replay=true" in read_only["branch"], run
        assert REPLAY_DIR_OVERRIDE in read_only["branch"], run
        # The provider-key check stays, and only for the modes that are not read_only.
        assert 'elif [ -z "${CARIMBO_ANTHROPIC_API_KEY:-}" ]' in run_body, run
        assert run_body.count("secretspec set CARIMBO_ANTHROPIC_API_KEY") == 1, run
        # The Api starts under the unset-or-plain `env` prefix with the replay settings, and the
        # run is refused unless the Api says it is replay-only.
        assert '"${key_env[@]}" ASPNETCORE_ENVIRONMENT=Development' in run_body, run
        assert '"${replay_env[@]}"' in run_body, run
        assert "model gateway: replay-only" in run_body, run
        assert '--max-cost-usd "${max_cost}"' in run_body, run

    justfile = _read("justfile")
    assert re.search(
        r'^skeleton max_cost="1\.00" max_repairs="2" cache_mode="read_write":$', justfile, re.M
    )
    assert re.search(r'^dev-split max_cost="2\.50" cache_mode="read_write":$', justfile, re.M)
    assert re.search(
        r'^decisions max_cost="1\.00" cache_mode="read_write" model="" reserve="0\.25":$',
        justfile,
        re.M,
    )
    assert _test_split_leaks(justfile) == []


def test_docs_say_read_only_needs_no_provider_key() -> None:
    for name in ("README.md", "AGENTS.md", "justfile"):
        text = _read(name)
        assert not re.search(r"key must (still )?be present", text), name
    for name in ("README.md", "AGENTS.md"):
        assert "CARIMBO_REPLAY_CACHE_DIR" in _read(name), name


def _compose_text(service_lines: str) -> str:
    """A one-service compose document around the given indented service body lines."""
    return "services:\n  jaeger:\n    image: example/jaeger:2.20.0\n" + service_lines


def _ports_text(entry: str) -> str:
    return _compose_text(f"    ports:\n      - {entry}\n")


_OFF_LOOPBACK_PORTS = [
    pytest.param("0.0.0.0:4317:4317", id="unquoted-all-interfaces"),
    pytest.param('"0.0.0.0:4317:4317"', id="quoted-all-interfaces"),
    pytest.param('"4317:4317"', id="bare-short"),
    pytest.param('"4317"', id="container-only"),
    pytest.param('"4317:4317/tcp"', id="bare-short-tcp"),
    pytest.param('"0.0.0.0:4317:4317/udp"', id="all-interfaces-udp"),
    pytest.param('"${BIND:-0.0.0.0}:4317:4317"', id="interpolated-host"),
    pytest.param('"[::]:4317:4317"', id="ipv6-any"),
    pytest.param('"[::1]:4317:4317"', id="ipv6-loopback"),
    pytest.param('"localhost:4317:4317"', id="localhost-name"),
    pytest.param('"127.0.0.2:4317:4317"', id="adjacent-loopback-address"),
    pytest.param("53:53", id="unquoted-base-60-integer"),
    pytest.param('{target: 4317, published: "4317"}', id="long-without-host-ip"),
    pytest.param(
        '{target: 4317, published: "4317", host_ip: 0.0.0.0}', id="long-with-all-interfaces"
    ),
]


@pytest.mark.parametrize("entry", _OFF_LOOPBACK_PORTS)
def test_compose_exposure_fails_on_every_off_loopback_form(entry: str) -> None:
    problems = compose_exposure_problems(yaml.safe_load(_ports_text(entry)))
    assert len(problems) == 1, problems
    assert "'jaeger'" in problems[0]


@pytest.mark.parametrize("mode", ["host", "HOST"])
def test_compose_exposure_fails_on_host_network_mode(mode: str) -> None:
    compose = yaml.safe_load(_compose_text(f"    network_mode: {mode}\n"))
    problems = compose_exposure_problems(compose)
    assert len(problems) == 1, problems
    assert "'jaeger'" in problems[0]


@pytest.mark.parametrize(
    "service_lines",
    [
        pytest.param('    ports:\n      - "127.0.0.1:4317:4317"\n', id="short"),
        pytest.param('    ports:\n      - "127.0.0.1:4317:4317/tcp"\n', id="short-tcp"),
        pytest.param('    ports:\n      - "127.0.0.1:4317:4317/udp"\n', id="short-udp"),
        pytest.param('    ports:\n      - "127.0.0.1:4317-4318:4317-4318"\n', id="range"),
        pytest.param('    ports:\n      - "127.0.0.1::4317"\n', id="ephemeral-host-port"),
        pytest.param(
            '    ports:\n      - {target: 4317, published: "4317", host_ip: 127.0.0.1}\n',
            id="long-with-loopback",
        ),
        pytest.param("", id="no-ports-key"),
    ],
)
def test_compose_exposure_accepts_loopback_forms(service_lines: str) -> None:
    assert compose_exposure_problems(yaml.safe_load(_compose_text(service_lines))) == []


@pytest.mark.parametrize("text", ["", "services: {}\n"], ids=["empty-document", "empty-services"])
def test_compose_exposure_reports_an_empty_document(text: str) -> None:
    assert len(compose_exposure_problems(yaml.safe_load(text))) == 1


def test_compose_exposure_reports_every_bad_port() -> None:
    text = _compose_text('    ports:\n      - "0.0.0.0:4317:4317"\n      - "4318:4318"\n')
    assert len(compose_exposure_problems(yaml.safe_load(text))) == 2


# The private recipes that run the cases and then grade the run (D-21, IN-17).
GRADING_RECIPES = ("_skeleton-run", "_dev-split-run", "_eval-run", "_decisions-run")

# The exit statuses of run and grade, and what the recipe tail must exit with: the run's own status
# first (3 is the cost cap, 4 harness errors), the grade status otherwise.
TAIL_EXITS = (
    pytest.param(3, 2, 3, id="run-3-grade-2"),
    pytest.param(0, 2, 2, id="run-0-grade-2"),
    pytest.param(4, 0, 4, id="run-4-grade-0"),
    pytest.param(0, 0, 0, id="run-0-grade-0"),
)


@pytest.mark.parametrize("recipe", GRADING_RECIPES)
@pytest.mark.parametrize(("run_rc", "grade_rc", "expected"), TAIL_EXITS)
def test_a_grading_recipe_keeps_the_run_status_and_prints_the_summary_when_grading_fails(
    recipe: str, run_rc: int, grade_rc: int, expected: int
) -> None:
    body = _recipes()[recipe]
    grade_command = re.compile(r"carimbo-evals grade(-decisions)?\b")
    grade_lines = [i for i, line in enumerate(body) if grade_command.search(line)]
    assert len(grade_lines) == 1, recipe
    assert "grade_rc=$?" in body[grade_lines[0]], recipe
    init_lines = [i for i, line in enumerate(body) if line.strip() == "grade_rc=0"]
    assert len(init_lines) == 1 and init_lines[0] < grade_lines[0], recipe

    summary = next(i for i, line in enumerate(body) if 'echo "summary:' in line)
    tail = "\n".join(line.removeprefix("    ") for line in body[summary:])
    script = f"set -euo pipefail\nrun_dir=x\nrun_rc=$1\ngrade_rc=$2\n{tail}\n"
    # Only PATH, so the OTEL_EXPORTER_OTLP_ENDPOINT branch is off. The recipe itself never runs.
    result = subprocess.run(
        ["bash", "-c", script, "_", str(run_rc), str(grade_rc)],
        env={"PATH": os.environ["PATH"]},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == expected, result.stderr
    assert "summary: x/summary.md" in result.stdout.splitlines()
