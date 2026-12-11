"""Tests for scanning against a fake BlueZ that stops answering."""

import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    if sys.platform != "linux":
        assert False, "This backend is only available on Linux"

import asyncio

import pytest

if sys.platform != "linux":
    pytest.skip("skipping linux-only tests", allow_module_level=True)

from bleak import BleakScanner
from bleak.backends.bluezdbus import manager as manager_module
from bleak.backends.bluezdbus.manager import BlueZManager

from .conftest import ADAPTER_PATH
from .fake_bluez import StartDaemon


@pytest.fixture(autouse=True)
def short_call_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(manager_module, "CALL_TIMEOUT", 0.1)


async def test_start_times_out_when_start_discovery_is_not_answered(
    start_daemon: StartDaemon,
    global_instances: dict[asyncio.AbstractEventLoop, BlueZManager],
) -> None:
    daemon = await start_daemon()
    daemon.adapter.unanswered.add("StartDiscovery")

    scanner = BleakScanner()

    with pytest.raises(TimeoutError, match=f"StartDiscovery on {ADAPTER_PATH}"):
        await scanner.start()

    daemon.adapter.unanswered.clear()
    await scanner.start()
    await scanner.stop()

    assert daemon.adapter.calls == [
        "SetDiscoveryFilter",
        "StartDiscovery",
        "SetDiscoveryFilter",
        "StartDiscovery",
        "StopDiscovery",
        "SetDiscoveryFilter",
    ]


async def test_stop_times_out_when_stop_discovery_is_not_answered(
    start_daemon: StartDaemon,
    global_instances: dict[asyncio.AbstractEventLoop, BlueZManager],
) -> None:
    daemon = await start_daemon()

    scanner = BleakScanner()
    await scanner.start()

    daemon.adapter.unanswered.add("StopDiscovery")

    with pytest.raises(TimeoutError, match=f"StopDiscovery on {ADAPTER_PATH}"):
        await scanner.stop()

    assert daemon.adapter.calls == [
        "SetDiscoveryFilter",
        "StartDiscovery",
        "StopDiscovery",
    ]
