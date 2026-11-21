import asyncio
from functools import lru_cache
from logging import DEBUG, getLogger

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from bleak.exc import BleakCharacteristicNotFoundError

from .light_client_settings import get_settings


class LightClient:
    def __init__(self):
        self._settings = get_settings()
        self._logger = getLogger(LightClient.__name__)
        self._logger.setLevel(DEBUG)
        self._trigger = asyncio.Event()
        self._scanner = BleakScanner(self._bleak_detection)
        self._connection: asyncio.Task | None = None
        self._is_scanning: bool = False

    async def _bleak_detection(
        self, device: BLEDevice, advertisement: AdvertisementData
    ) -> None:
        if device.address != self._settings.light_mac_address:
            return

        if self._connection is None or self._connection.done():
            await self._stop_scanning()
            self._logger.debug("Device found, connecting")
            self._connection = asyncio.create_task(self._connect(device))

    def start(self) -> None:
        self._logger.debug(f"Starting {LightClient.__name__}")
        self._start()

    def _start(self) -> None:
        if not self._is_scanning:
            asyncio.create_task(self._scanner.start())
            self._is_scanning = True

    async def _stop_scanning(self) -> None:
        await self._scanner.stop()
        self._is_scanning = False

    async def stop(self) -> None:
        self._logger.debug(f"Stopping {LightClient.__name__}")
        await self._stop_scanning()

        if self._connection is not None:
            self._connection.cancel()
            await self._connection

    def trigger(self) -> None:
        self._trigger.set()

    @property
    def connected(self):
        return self._connection is not None and not self._connection.done()

    async def _send_light_trigger(self, client: BleakClient) -> None:
        try:
            await client.write_gatt_char(
                self._settings.trigger_light_uuid, bytes([True]), True
            )
            self._logger.debug("Triggered Light!")
        except BleakCharacteristicNotFoundError:
            self._logger.critical(
                "Failed to find characteristic uuid! -> ", exc_info=True
            )

    def _disconnect(self, client: BleakClient):
        self._logger.warning("Client Disconnected!")
        self._start()

    async def _connect(self, device: BLEDevice):
        async with BleakClient(
            device, disconnected_callback=self._disconnect
        ) as client:
            try:
                while await self._trigger.wait():
                    await self._send_light_trigger(client)
                    self._trigger.clear()
            except asyncio.CancelledError:
                self._logger.debug("Connection canceled, closing")


@lru_cache
def get_light_client() -> LightClient:
    return LightClient()
