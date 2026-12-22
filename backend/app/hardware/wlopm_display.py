import asyncio
import os
from pathlib import Path

from app.core.constants import WAYLAND_DISPLAY, XDG_RUNTIME_DIR
from app.hardware.display import DisplayControllerError, Power


class WlopmDisplayController:
    def __init__(
        self,
        output: str,
        runtime_dir: str,
        wayland_display: str,
        binary: Path,
    ) -> None:
        self._output = output
        self._runtime_dir = runtime_dir
        self._wayland_display = wayland_display
        self._binary = binary

    async def set_power(self, power: Power) -> None:
        environment = os.environ.copy()
        environment[XDG_RUNTIME_DIR] = self._runtime_dir
        environment[WAYLAND_DISPLAY] = self._wayland_display

        operation = "--on" if power is Power.ON else "--off"

        try:
            process = await asyncio.create_subprocess_exec(
                str(self._binary),
                operation,
                self._output,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=environment,
            )
        except OSError as exc:
            raise DisplayControllerError("Could not start wlopm") from exc

        try:
            _, stderr = await asyncio.wait_for(process.communicate(), timeout=5)
        except TimeoutError as exc:
            if process.returncode is None:
                process.kill()
            await process.communicate()
            raise DisplayControllerError("wlopm timed out") from exc
        except asyncio.CancelledError:
            if process.returncode is None:
                process.kill()
            await process.communicate()
            raise

        if process.returncode != 0:
            detail = stderr.decode(errors="replace").strip()
            raise DisplayControllerError(detail or "wlopm failed")
