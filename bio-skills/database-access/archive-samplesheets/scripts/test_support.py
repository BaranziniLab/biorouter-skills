"""Shared helpers for the offline tests of the query scripts. Invented data only; no network."""
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest


def load(name, filename):
    path = os.path.join(os.path.dirname(os.path.abspath(filename)), name)
    spec = importlib.util.spec_from_file_location(name[:-3], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeResponse:
    def __init__(self, payload, status=200):
        self._raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.status = status

    def read(self, n=-1):
        return self._raw if n < 0 else self._raw[:n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Args:
    def __init__(self, **kw):
        self.send = False
        self.confirm_public_query = False
        self.max_requests = 10
        self.output = None
        self.__dict__.update(kw)


def never_open(request, timeout):
    raise AssertionError("a request was sent in a dry run: %s" % request.full_url)
