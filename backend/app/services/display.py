import asyncio
import logging
from contextlib import suppress

from app.hardware.display import (
    DisplayController,
    DisplayControllerError,
    Power,
)

logger = logging.getLogger("app.display")


class DisplayService:
    def __init__(
        self,
        controller: DisplayController,
        awake_seconds: float,
    ) -> None:
        self._controller = controller
        self._awake_seconds = awake_seconds
        self._power: Power | None = None
        self._standby_task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()
        self._subscribers: set[asyncio.Queue[Power | None]] = set()

    @property
    def power(self) -> Power | None:
        return self._power

    async def start(self) -> None:
        await self.set_power(Power.ON)

    async def set_power(self, power: Power) -> None:
        async with self._lock:
            await self._controller.set_power(power)

            old_standby_task = self._standby_task
            if old_standby_task is not None:
                old_standby_task.cancel()

            self._standby_task = (
                asyncio.create_task(self._standby_after_delay())
                if power is Power.ON
                else None
            )

            if self._power is not power:
                self._power = power
                self._publish()

    async def _standby_after_delay(self) -> None:
        try:
            await asyncio.sleep(self._awake_seconds)

            async with self._lock:
                if self._standby_task is not asyncio.current_task():
                    return

                await self._controller.set_power(Power.OFF)

                if self._power is not Power.OFF:
                    self._power = Power.OFF
                    self._publish()
        except DisplayControllerError:
            logger.exception("Automatic display standby failed")
        finally:
            if self._standby_task is asyncio.current_task():
                self._standby_task = None

    def subscribe(self) -> asyncio.Queue[Power | None]:
        updates: asyncio.Queue[Power | None] = asyncio.Queue(maxsize=1)
        updates.put_nowait(self._power)
        self._subscribers.add(updates)
        return updates

    def unsubscribe(self, updates: asyncio.Queue[Power | None]) -> None:
        self._subscribers.discard(updates)

    def _publish(self) -> None:
        for updates in self._subscribers:
            if updates.full():
                updates.get_nowait()
            updates.put_nowait(self._power)

    async def stop(self) -> None:
        timer = self._standby_task
        self._standby_task = None

        if timer is not None:
            timer.cancel()
            with suppress(asyncio.CancelledError):
                await timer
