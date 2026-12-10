"""
Tests for ModeBaseProtocol: the type contract of an output mode must stay in step with ModeBase.
"""
import inspect

import pytest

from simplibs.exception import LOG, ONELINE, PRETTY, SIMPLE, ModeBase
from simplibs.exception.protocols import ModeBaseProtocol


@pytest.mark.parametrize("mode", [LOG, ONELINE, PRETTY, SIMPLE], ids=["LOG", "ONELINE", "PRETTY", "SIMPLE"])
def test_every_built_in_mode_satisfies_it(mode):
    assert isinstance(mode, ModeBaseProtocol)


def test_an_unrelated_object_does_not_satisfy_it():
    assert not isinstance(object(), ModeBaseProtocol)


def test_an_object_with_the_right_methods_satisfies_it_without_inheriting_the_base_class():
    """The protocol is about shape; that the settings still want `ModeBase` is a separate, nominal check."""

    class Duck:
        def render(self, data, *, validate=True):
            return ""

        def _render(self, data):
            return ""

        def __repr__(self):
            return "<Duck mode>"

    assert isinstance(Duck(), ModeBaseProtocol)
    assert not isinstance(Duck(), ModeBase)


def test_render_has_the_signature_of_the_base_class():
    """`render` is the public entry point: the protocol must not promise other parameters than the class has."""
    assert inspect.signature(ModeBaseProtocol.render) == inspect.signature(ModeBase.render)
