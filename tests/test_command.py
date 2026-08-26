from contextlib import redirect_stdout
from io import StringIO
import types
from unittest import TestCase
from unittest.mock import patch

from django.conf import settings


if not settings.configured:
    settings.configure(
        DATABASES={
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": ":memory:",
            },
        },
        INSTALLED_APPS=(),
        SECRET_KEY="test",
    )


from orm_fixtures.management.commands.orm_fixtures import Command, load


class CommandTests(TestCase):
    def test_load_reports_and_runs_fixture(self):
        calls = []
        output = StringIO()

        with redirect_stdout(output):
            load("example.fixture", lambda verbosity: calls.append(verbosity), 2)

        self.assertEqual(output.getvalue(), "Loading ORM fixture: example.fixture\n")
        self.assertEqual(calls, [2])

    @patch.object(settings, "INSTALLED_APPS", ("example",))
    @patch("orm_fixtures.management.commands.orm_fixtures.import_module")
    def test_delayed_fixture_runs_after_its_requirement(self, import_module):
        calls = []
        fixtures = types.ModuleType("example.orm_fixtures")

        def first(verbosity):
            calls.append(("first", verbosity))

        first.__module__ = fixtures.__name__
        first.requires = first._requires = ()
        fixtures.first = first

        def second(verbosity):
            calls.append(("second", verbosity))

        second.__module__ = fixtures.__name__
        second.requires = second._requires = ("example.first",)
        fixtures.second = second
        import_module.return_value = fixtures

        Command().handle("second", "first", verbosity=0)

        self.assertEqual(calls, [("first", 0), ("second", 0)])
