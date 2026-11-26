from Ammeters.base_ammeter import AmmeterEmulatorBase
from src.utils.Utils import generate_random_float


class GreenleeAmmeter(AmmeterEmulatorBase):
    """Greenlee ammeter emulator calculating current via Ohm's Law."""

    # =========================================================================
    # Protocol Definition
    # =========================================================================
    @property
    def get_current_command(self) -> bytes:
        return b'MEASURE_GREENLEE -get_measurement'

    # =========================================================================
    # Measurement Simulation (Ohm's Law)
    # =========================================================================
    def measure_current(self) -> float:
        voltage = generate_random_float(1.0, 10.0)      # V in Volts
        resistance = generate_random_float(0.1, 100.0)  # R in Ohms
        current = voltage / resistance                  # I = V / R
        print(f"Greenlee Ammeter - Voltage: {voltage}V, Resistance: {resistance}Ω, Current: {current}A")
        return current
