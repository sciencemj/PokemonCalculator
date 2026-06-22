import pytest

import i18n


@pytest.fixture(autouse=True)
def _reset_language():
    """Reset i18n to its default before every test so a test that switches
    language can't leak into the next (esp. the Korean-label assertions)."""
    i18n.reset_language()
    yield
    i18n.reset_language()
