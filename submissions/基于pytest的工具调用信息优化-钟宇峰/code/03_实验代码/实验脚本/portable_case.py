"""Separate portable test. No changes to the original project tests."""
import os
import click

def test_writable_existing_file(monkeypatch):
    f='test_portable_access.py'
    with monkeypatch.context() as m:
        m.setattr(os,'access',lambda *args: True)
        value=click.Path(readable=False,writable=True).convert(str(f),None,None)
    assert value==str(f)
