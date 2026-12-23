"""Verify that `rosu_pp_py.pyi` describes the compiled module."""

import ast
import inspect
import pathlib
import re

import pytest

import rosu_pp_py as rosu

from .conftest import FIXTURES

STUB = ast.parse(
    (pathlib.Path(__file__).parent.parent / "rosu_pp_py.pyi").read_text("utf-8")
)
CLASSES = {node.name: node for node in STUB.body if isinstance(node, ast.ClassDef)}

MAPS = {
    "osu!": "2785319.osu",
    "osu!taiko": "1028484.osu",
    "osu!catch": "2118524.osu",
    "osu!mania": "1638954.osu",
}


def functions(name: str) -> list[ast.FunctionDef]:
    return [node for node in CLASSES[name].body if isinstance(node, ast.FunctionDef)]


def stub_members(name: str) -> set[str]:
    members = set()

    for node in CLASSES[name].body:
        if isinstance(node, ast.FunctionDef):
            members.add(node.name)
        elif isinstance(node, ast.AnnAssign):
            members.add(node.target.id)
        elif isinstance(node, ast.Assign):
            members.update(target.id for target in node.targets)

    return {member for member in members if not member.startswith("_")}


def test_classes():
    module = {name for name, _ in inspect.getmembers(rosu, inspect.isclass)}

    assert module == set(CLASSES)


@pytest.mark.parametrize("name", [name for name in CLASSES if "Error" not in name])
def test_members(name):
    module = {member for member in dir(getattr(rosu, name)) if member[0] != "_"}

    assert module == stub_members(name)


@pytest.mark.parametrize("name", [name for name in CLASSES if "Error" not in name])
def test_signatures(name):
    for function in functions(name):
        if function.name.startswith("_") or function.decorator_list:
            continue

        method = getattr(getattr(rosu, name), function.name)
        params = list(inspect.signature(method).parameters.values())
        args = function.args.args

        assert [param.name for param in params] == [arg.arg for arg in args], (
            function.name
        )

        n_optional = sum(param.default is not param.empty for param in params)
        assert n_optional == len(function.args.defaults), function.name


@pytest.mark.parametrize("mode", MAPS)
def test_available_modes(mode):
    """The docs must name exactly those modes for which a field is available."""

    map = rosu.Beatmap(path=str(FIXTURES / MAPS[mode]))
    perf = rosu.Performance(accuracy=97).calculate(map)
    results = {
        "DifficultyAttributes": perf.difficulty,
        "PerformanceAttributes": perf,
        "Strains": rosu.Difficulty().strains(map),
    }

    for name, result in results.items():
        for function in functions(name):
            if "None" not in ast.unparse(function.returns):
                continue

            field = f"{name}.{function.name}"
            doc = ast.get_docstring(function) or ""

            if function.name == "state":
                continue

            # A trailing dot belongs to the sentence
            modes = set(re.findall(r"osu!(?:taiko|catch|mania)?", doc))
            assert modes, f"{field} does not name any modes"

            is_set = getattr(result, function.name) is not None

            if "*optionally*" in doc:
                assert mode in modes or not is_set, field
            else:
                assert is_set == (mode in modes), field
