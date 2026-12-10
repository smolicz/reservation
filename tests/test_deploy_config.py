"""The shipped Caddy and gunicorn settings must fit together."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _seconds(value):
    number, unit = re.fullmatch(r"(\d+)(s|m)?", value).groups()
    return int(number) * (60 if unit == "m" else 1)


def _gunicorn_keep_alive():
    found = re.findall(r"--keep-alive\s+(\d+)", (ROOT / "entrypoint.sh").read_text())
    assert len(found) == 1, "entrypoint.sh should set --keep-alive once"
    return int(found[0])


@pytest.mark.parametrize("name", ["Caddyfile", "Caddyfile.multi"])
def test_caddy_closes_idle_app_connections_before_gunicorn(name):
    # If gunicorn closed an idle connection first, Caddy could send a form on it just as it
    # closes; Caddy does not resend a POST, so the visitor would get a 502.
    found = re.findall(r"^\s*keepalive\s+(\S+)\s*$", (ROOT / name).read_text(), re.MULTILINE)
    assert len(found) == 1, f"{name} should set the reverse proxy's keepalive once"
    assert _seconds(found[0]) < _gunicorn_keep_alive()


def test_jobs_wait_for_the_migrations():
    # On a new install (or an upgrade) the jobs container starts with the app; its first round
    # must not run before the app container has applied the migrations.
    script = (ROOT / "entrypoint.sh").read_text()
    jobs = script[script.index("jobs)"):script.index(";;")]
    assert jobs.index("migrate --check") < jobs.index("run_jobs")
