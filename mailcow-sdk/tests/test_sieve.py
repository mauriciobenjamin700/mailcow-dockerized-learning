"""SieveClient tests (skip if sievelib is not installed)."""

import importlib.util

import pytest

from mailcow_sdk import MailcowSettings

sievelib_available: bool = importlib.util.find_spec("sievelib") is not None


@pytest.mark.skipif(sievelib_available, reason="sievelib is installed; the import-guard path can't be reached.")
def test_sieve_client_raises_without_sievelib(settings: MailcowSettings) -> None:
    """Without the optional dep, constructing SieveClient must fail clearly."""
    from mailcow_sdk import SieveClient
    from mailcow_sdk.exceptions import TransportError

    with pytest.raises(TransportError, match="sievelib"):
        SieveClient(settings)


@pytest.mark.skipif(not sievelib_available, reason="sievelib not installed")
def test_sieve_client_constructs_when_dep_present(settings: MailcowSettings) -> None:
    """With the optional dep, construction must succeed."""
    from mailcow_sdk import SieveClient

    client = SieveClient(settings)
    assert client.settings is settings
