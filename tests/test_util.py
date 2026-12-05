"""Tests for TGScheduler.util.Enum."""

from TGScheduler.util import Enum


def test_enum_values():
    colors = Enum("red", "green", "blue")
    assert colors.red.Value == 0
    assert colors.green.Value == 1
    assert colors.blue.Value == 2


def test_enum_value_enumtype_backref():
    colors = Enum("red", "green", "blue")
    assert colors.red.EnumType is colors
    assert colors.blue.EnumType is colors


def test_enum_iteration():
    colors = Enum("red", "green", "blue")
    values = list(colors)
    assert values == [colors.red, colors.green, colors.blue]
    assert [v.Value for v in colors] == [0, 1, 2]


def test_enum_len():
    assert len(Enum("a")) == 1
    assert len(Enum("a", "b", "c", "d")) == 4


def test_enum_indexing():
    colors = Enum("red", "green", "blue")
    assert colors[0] is colors.red
    assert colors[1] is colors.green
    assert colors[2] is colors.blue


def test_enum_repr():
    colors = Enum("red", "green", "blue")
    assert repr(colors) == "Enum('red', 'green', 'blue')"
    assert repr(colors.red) == "red"
    assert repr(colors.blue) == "blue"
    assert str(colors) == "enum (red, green, blue)"


def test_enum_value_hash_and_eq_same_enum():
    colors = Enum("red", "green", "blue")
    assert colors.red == colors.red
    assert colors.red != colors.green
    assert not (colors.red == colors.blue)
    assert hash(colors.red) == hash(0)
    assert hash(colors.green) == hash(colors.green)
    # values from the same enum are usable as dict keys / in sets
    assert len({colors.red, colors.red, colors.green}) == 2
    mapping = {colors.red: "r"}
    assert mapping[colors.red] == "r"
