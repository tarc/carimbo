"""Recipe arguments are data: the justfile guard (D-15, Phase 3 IN-03).

A recipe parameter written as ``{{ param }}`` is pasted into the recipe's shell text before bash
runs, so a value with a quote or a semicolon executes. Every parameter therefore reaches bash only
as a quoted positional (``[positional-arguments]``) and carries an ``[arg('name', pattern='...')]``
attribute, so that ``just`` itself refuses a malformed value before the body runs.

Each check is a pure function over the justfile text, returning a list of problem messages, so the
negative tests can feed it a synthetic recipe and prove it reports the problem.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

# A parameter in a recipe header: an optional `*`, `+` or `$` marker, the name, an optional default.
PARAMETER = re.compile(
    r"""(?P<marker>[*+$]?)(?P<name>[A-Za-z_][A-Za-z0-9_-]*)(?:=(?:"[^"]*"|'[^']*'|[^\s"']+))?"""
)
HEADER_START = re.compile(r"^@?(?P<name>[A-Za-z_][A-Za-z0-9_-]*)(?=[\s:])")
INTERPOLATION = re.compile(r"\{\{(?P<expression>.*?)\}\}")
ARG_ATTRIBUTE = re.compile(
    r"""^\[arg\(\s*['"](?P<name>[A-Za-z0-9_-]+)['"]\s*,[^\]]*\bpattern\s*="""
)


@dataclass
class Recipe:
    name: str
    line: int
    parameters: list[tuple[str, str]]  # (marker, name)
    attributes: list[str]
    body: list[tuple[int, str]] = field(default_factory=list)  # (line number, text)


def _header_parameters(header: str) -> list[tuple[str, str]] | None:
    """The parameters of a recipe header, or None when the line is not a recipe header."""
    match = HEADER_START.match(header)
    if match is None:
        return None
    rest = header[match.end() :]
    # The first colon outside quotes ends the parameter list (dependencies follow it).
    quote = ""
    end = None
    for index, char in enumerate(rest):
        if quote:
            if char == quote:
                quote = ""
        elif char in "\"'":
            quote = char
        elif char == ":":
            end = index
            break
    if end is None or rest[end : end + 2] == ":=":
        return None
    return [
        (m["marker"], m["name"])
        for m in PARAMETER.finditer(rest[:end])
        if m.start() == 0 or rest[: m.start()][-1:].isspace()
    ]


def parse_recipes(text: str) -> list[Recipe]:
    """Every recipe of a justfile with its parameters, the attribute lines above it and its body."""
    recipes: list[Recipe] = []
    attributes: list[str] = []
    current: Recipe | None = None
    for number, line in enumerate(text.splitlines(), start=1):
        if line and not line[0].isspace():
            current = None
            if line.startswith("["):
                attributes.append(line)
                continue
            if line.startswith("#"):
                continue
            parameters = _header_parameters(line)
            if parameters is None:
                attributes = []
                continue
            current = Recipe(
                HEADER_START.match(line)["name"],  # type: ignore[index]
                number,
                parameters,
                attributes,
            )
            recipes.append(current)
            attributes = []
        elif current is not None:
            current.body.append((number, line))
    return recipes


def parameter_interpolations(text: str) -> list[str]:
    """Body lines that paste a recipe parameter into the shell text with ``{{ param }}``.

    Global variables (``{{ codegen }}``) and functions (``{{ just_executable() }}``) are not
    parameters, so they are not reported.
    """
    problems: list[str] = []
    for recipe in parse_recipes(text):
        names = [name for _, name in recipe.parameters]
        for number, line in recipe.body:
            for match in INTERPOLATION.finditer(line):
                for name in names:
                    if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w(-])", match["expression"]):
                        problems.append(
                            f"{recipe.name} (line {number}): {{{{ {name} }}}} is pasted into "
                            f"the shell text: {line.strip()}"
                        )
    return problems


def parameters_without_pattern(text: str) -> list[str]:
    """Parameters lacking an ``[arg('name', pattern=...)]`` line, recipes lacking positionals.

    A variadic parameter (``*flags``, ``+cmd``) cannot carry a pattern; it is forwarded as ``"$@"``.
    """
    problems: list[str] = []
    for recipe in parse_recipes(text):
        if not recipe.parameters:
            continue
        if "[positional-arguments]" not in recipe.attributes:
            problems.append(f"{recipe.name}: has parameters but no [positional-arguments]")
        patterned = {
            m["name"] for attribute in recipe.attributes if (m := ARG_ATTRIBUTE.match(attribute))
        }
        for marker, name in recipe.parameters:
            if marker in ("*", "+"):
                continue
            if name not in patterned:
                problems.append(f"{recipe.name}: parameter {name} has no [arg] pattern")
    return problems


def _justfile() -> str:
    return (REPO_ROOT / "justfile").read_text(encoding="utf-8")


def test_the_justfile_pastes_no_recipe_parameter_into_shell_text() -> None:
    assert parameter_interpolations(_justfile()) == []


def test_every_parameter_is_checked_by_a_pattern_and_read_as_a_positional() -> None:
    assert parameters_without_pattern(_justfile()) == []


def test_the_guard_sees_the_recipes_it_guards() -> None:
    # A parser that found no parameters would make both checks above vacuous.
    by_name = {recipe.name: recipe for recipe in parse_recipes(_justfile())}
    for name, parameters in {
        "skeleton": ["max_cost", "max_repairs", "cache_mode"],
        "dev-split": ["max_cost", "cache_mode"],
        "eval-run": ["model", "effort", "max_cost", "reserve", "flags"],
        "_eval-run": ["model", "effort", "max_cost", "reserve", "flags"],
        "_live-ci-run": ["model", "cap"],
        "decisions": ["max_cost", "cache_mode", "model", "reserve"],
        "_decisions-run": ["max_cost", "cache_mode", "model", "reserve"],
        "replay": ["report"],
        "count-misses": ["report"],
        "replay-gate": ["mode"],
        "_with-replay-api": ["fixtures", "cmd"],
        "_with-provider-key": ["cmd"],
    }.items():
        assert [n for _, n in by_name[name].parameters] == parameters, name
    assert by_name["live-ci"].parameters == []


def test_a_parameter_pasted_into_a_flag_is_flagged() -> None:
    text = "foo x:\n    echo --max-cost-usd {{ x }}\n"
    assert len(parameter_interpolations(text)) == 1
    assert "{{ x }}" in parameter_interpolations(text)[0]
    # Any spacing, and inside a quoted word or an expression.
    assert parameter_interpolations('foo x:\n    echo "{{x}}"\n')
    assert parameter_interpolations("foo x='1':\n    echo {{ replace(x, '.', '-') }}\n")


def test_functions_variables_and_parameterless_recipes_are_not_flagged() -> None:
    text = (
        'codegen := "x.py"\n'
        "foo x:\n"
        '    "{{ just_executable() }}" --justfile "{{ justfile() }}" run "$1"\n'
        "    uv run {{ codegen }}\n"
        "bar:\n"
        "    echo {{ codegen }}\n"
    )
    assert parameter_interpolations(text) == []
    # The `x` in `{{ xcodegen }}` is another name, not the parameter.
    assert parameter_interpolations("foo x:\n    echo {{ xcodegen }}\n") == []


def test_a_parameter_without_a_pattern_or_positionals_is_flagged() -> None:
    bare = 'foo x:\n    echo "$1"\n'
    problems = parameters_without_pattern(bare)
    assert any("no [positional-arguments]" in p for p in problems)
    assert any("parameter x has no [arg] pattern" in p for p in problems)
    unpatterned = "[positional-arguments]\nfoo x y='1':\n    echo\n"
    assert len(parameters_without_pattern(unpatterned)) == 2
    good = "[arg('x', pattern='[0-9]+')]\n[positional-arguments]\nfoo x *rest:\n    echo \"$@\"\n"
    assert parameters_without_pattern(good) == []
    # An [arg] without a pattern does not count.
    assert parameters_without_pattern(
        "[arg('x', long='x')]\n[positional-arguments]\nfoo x:\n    echo\n"
    )


def test_a_recipe_without_parameters_needs_nothing() -> None:
    assert parameters_without_pattern("foo:\n    echo hi\n") == []
    assert parameters_without_pattern("set shell := ['bash']\nx := 'y'\nfoo: bar\n    echo\n") == []


def test_eval_run_forwards_no_empty_argument_without_trailing_flags() -> None:
    # `"${@:5}"` expands to nothing when the recipe got only its four parameters.
    script = (
        'set -- m e 1.00 0.03; none=("${@:5}"); printf "%s;" "${#none[@]}"; '
        'set -- m e 1.00 0.03 --a "b c"; some=("${@:5}"); '
        'printf "%s;%s;%s" "${#some[@]}" "${some[@]}"'
    )
    done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=True)
    assert done.stdout == "0;2;--a;b c"
    assert '"${@:5}"' in _justfile()


needs_just = pytest.mark.skipif(shutil.which("just") is None, reason="just is not on PATH")


@needs_just
@pytest.mark.parametrize(
    "args",
    [
        ("skeleton", "1.0x"),
        ("skeleton", "1.00", "9", "read_write"),
        ("dev-split", "2.50", "bogus"),
        ("eval-run", "claude-haiku-5-5", "extreme", "1.00", "0.03"),
        ("eval-run", "bad model", "medium", "1.00", "0.03"),
        ("decisions", "1.00", "read_only", "claude-haiku-5-5;", "0.25"),
        ("replay", "a;b"),
        ("replay", ".hidden"),
        ("count-misses", "../x"),
        ("replay-gate", "skip"),
    ],
)
def test_just_refuses_a_malformed_argument_before_any_recipe_runs(args: tuple[str, ...]) -> None:
    done = subprocess.run(
        ["just", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=False
    )
    assert done.returncode == 1, f"{done.stdout}\n{done.stderr}"
    assert "does not match pattern" in done.stderr


@needs_just
@pytest.mark.parametrize(
    ("recipe", "valid", "index"),
    [
        ("skeleton", ["1.00", "2", "read_only"], 0),
        ("dev-split", ["2.50", "read_only"], 0),
        ("eval-run", ["claude-haiku-5-5", "medium", "1.00", "0.03"], 0),
        ("decisions", ["1.00", "read_only", "", "0.25"], 2),
        ("replay", ["x"], 0),
    ],
)
def test_a_hostile_argument_starts_nothing(
    tmp_path: Path, recipe: str, valid: list[str], index: int
) -> None:
    marker = tmp_path / "marker"
    args = list(valid)
    args[index] = f'x"; touch {marker}; "'
    done = subprocess.run(
        ["just", recipe, *args], cwd=REPO_ROOT, capture_output=True, text=True, check=False
    )
    assert done.returncode == 1, f"{done.stdout}\n{done.stderr}"
    assert "does not match pattern" in done.stderr
    assert not marker.exists()


@needs_just
def test_the_empty_default_model_and_valid_trailing_flags_pass_the_patterns() -> None:
    dry = subprocess.run(
        ["just", "--dry-run", "decisions", "1.00", "read_only"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert dry.returncode == 0, dry.stderr
    flags = subprocess.run(
        [
            "just",
            "--dry-run",
            "eval-run",
            "claude-haiku-5-5",
            "medium",
            "1.00",
            "0.03",
            "--split",
            "dev",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert flags.returncode == 0, flags.stderr
    assert '_eval-run "$@"' in flags.stderr
