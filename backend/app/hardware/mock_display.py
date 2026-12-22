from app.hardware.display import Power


class MockDisplayController:
    def __init__(self) -> None:
        self.power: Power | None = None

    async def set_power(self, power: Power) -> None:
        self.power = power
