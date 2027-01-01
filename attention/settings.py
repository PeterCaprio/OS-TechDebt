"""Every threshold and scope rule in one place."""
import re

YEARS = list(range(2018, 2027))
WINDOWS = {"6m": 182, "1y": 365, "2y": 730, "5y": 1826}
# Five years before the end of 2018 reaches back to before reviewers were named.
SKIP = {(2018, 1826)}
MAX_FILES = 30
ACTIVE_DAYS = 180
ACTIVE_MIN = 3
KNOWN_MIN = 3

CORE = re.compile(r"^(lib|src)/")
TESTS = re.compile(r"^test/(?!fixtures/)")
EXCLUDE = re.compile(r"\.(png|jpe?g|gif|svg|ico|snapshot|snap|pem|crt|cert|key|json|md)$", re.I)


def in_scope(path: str) -> bool:
    return bool((CORE.match(path) or TESTS.match(path)) and not EXCLUDE.search(path))
