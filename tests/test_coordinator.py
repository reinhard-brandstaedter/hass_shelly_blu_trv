"""Regression tests for BLE access during startup."""

import asyncio
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from custom_components.shelly_blu_trv import coordinator as trv


class StartupProbeTest(IsolatedAsyncioTestCase):
    async def test_waiting_for_device_leaves_proxy_available(self):
        with patch.object(
            trv.ActiveBluetoothDataUpdateCoordinator, "__init__", return_value=None
        ):
            coordinator = trv.ShellyBluTrvCoordinator(
                Mock(), Mock(), "00:00:00:00:00:01", "Test TRV",
                preferred_proxy="test-proxy",
            )
        slot = asyncio.Semaphore(1)
        with (
            patch.dict(trv._proxy_semaphores, {"test-proxy": slot}),
            patch.object(coordinator, "_refresh_ble_device"),
            patch.object(coordinator, "_client", new_callable=AsyncMock) as client,
        ):
            # A poll holds the device lock and still needs the proxy slot.
            async with coordinator._device_lock:
                probe = asyncio.create_task(coordinator._async_startup_probe_impl())
                # Let the probe run until it waits for the device.
                await asyncio.sleep(0)
                slot_held_while_waiting = slot.locked()

            await probe
            self.assertFalse(slot_held_while_waiting)
            client.async_set_time.assert_awaited_once()
