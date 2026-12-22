"""Behavioral tests for monitor state and the startup standby timer."""

import asyncio

from app.hardware.display import DisplayControllerError, Power
from app.hardware.mock_display import MockDisplayController
from app.services.display import DisplayService


class FailingDisplayController(MockDisplayController):
    def __init__(self) -> None:
        super().__init__()
        self.fail_on: Power | None = None

    async def set_power(self, power: Power) -> None:
        if power is self.fail_on:
            raise DisplayControllerError("simulated hardware failure")
        await super().set_power(power)


class RecordingDisplayController(MockDisplayController):
    def __init__(self) -> None:
        super().__init__()
        self.commands: list[Power] = []

    async def set_power(self, power: Power) -> None:
        self.commands.append(power)
        await super().set_power(power)


def assert_power_is(actual: Power | None, expected: Power) -> None:
    """Check state after an await, which can change it outside mypy's view."""
    assert actual is expected


def test_start_wakes_display_then_automatically_enters_standby() -> None:
    async def exercise() -> None:
        controller = MockDisplayController()
        service = DisplayService(controller, awake_seconds=0.01)
        updates = service.subscribe()

        try:
            assert await updates.get() is None
            await service.start()
            assert controller.power is Power.ON
            assert await updates.get() is Power.ON

            assert await asyncio.wait_for(updates.get(), timeout=1) is Power.OFF
            assert_power_is(controller.power, Power.OFF)
            assert service.power is Power.OFF
        finally:
            service.unsubscribe(updates)
            await service.stop()

    asyncio.run(exercise())


def test_failed_command_preserves_confirmed_state_and_emits_no_update() -> None:
    async def exercise() -> None:
        controller = FailingDisplayController()
        service = DisplayService(controller, awake_seconds=60)
        await service.start()
        updates = service.subscribe()

        try:
            assert await updates.get() is Power.ON
            controller.fail_on = Power.OFF
            try:
                await service.set_power(Power.OFF)
            except DisplayControllerError:
                pass
            else:
                raise AssertionError(
                    "A failed controller command must reach the caller"
                )

            assert service.power is Power.ON
            assert controller.power is Power.ON
            assert updates.empty()
        finally:
            service.unsubscribe(updates)
            await service.stop()

    asyncio.run(exercise())


def test_manual_off_cancels_pending_standby_and_new_on_restarts_timer() -> None:
    async def exercise() -> None:
        controller = RecordingDisplayController()
        service = DisplayService(controller, awake_seconds=0.2)
        await service.start()

        try:
            await service.set_power(Power.OFF)
            await asyncio.sleep(0.22)
            assert service.power is Power.OFF
            assert controller.commands == [Power.ON, Power.OFF]

            await service.set_power(Power.ON)
            assert_power_is(service.power, Power.ON)
            await asyncio.sleep(0.11)
            await service.set_power(Power.ON)
            await asyncio.sleep(0.11)
            assert_power_is(service.power, Power.ON)

            updates = service.subscribe()
            try:
                assert await updates.get() is Power.ON
                assert await asyncio.wait_for(updates.get(), timeout=1) is Power.OFF
                assert service.power is Power.OFF
            finally:
                service.unsubscribe(updates)
        finally:
            await service.stop()

    asyncio.run(exercise())
