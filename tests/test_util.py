"""Tests for tgext.scheduler.util.Method, the stdlib enum backing
tgext.scheduler.scheduler.method."""

from tgext.scheduler.util import Method


def test_method_values():
    assert Method.sequential.value == 0
    assert Method.forked.value == 1
    assert Method.threaded.value == 2


def test_method_members_accessible_as_attributes():
    assert Method.sequential is Method["sequential"]
    assert Method.forked is Method["forked"]
    assert Method.threaded is Method["threaded"]


def test_method_iteration_and_len():
    values = list(Method)
    assert values == [Method.sequential, Method.forked, Method.threaded]
    assert len(Method) == 3


def test_method_name_lookup():
    assert Method["sequential"] is Method.sequential
    assert Method["threaded"] is Method.threaded


def test_method_equality_and_hash():
    assert Method.sequential == Method.sequential
    assert Method.sequential != Method.forked
    assert Method.threaded != Method.forked
    assert hash(Method.sequential) == hash(Method.sequential)
    # members are usable as dict keys / in sets
    assert len({Method.sequential, Method.sequential, Method.forked}) == 2
    mapping = {Method.sequential: "s"}
    assert mapping[Method.sequential] == "s"


def test_method_repr():
    assert repr(Method.sequential) == "<Method.sequential: 0>"
    assert repr(Method.threaded) == "<Method.threaded: 2>"
