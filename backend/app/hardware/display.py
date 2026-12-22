from enum import StrEnum
from typing import Protocol


class Power(StrEnum):
    ON = "on"
    OFF = "off"


class DisplayControllerError(RuntimeError):
    pass


class DisplayController(Protocol):
    async def set_power(self, power: Power) -> None: ...
