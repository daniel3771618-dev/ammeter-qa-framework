from Ammeters.base_ammeter import AmmeterEmulatorBase
from src.utils.Utils import generate_random_float


class EntesAmmeter(AmmeterEmulatorBase):
    """ENTES ammeter emulator based on Hall-effect magnetic field sensing."""

    # =========================================================================
    # Protocol Definition
    # =========================================================================
    @property
    def get_current_command(self) -> bytes:
        return b'MEASURE_ENTES -get_data'

    # =========================================================================
    # Measurement Simulation (Hall Effect)
    # =========================================================================
    def measure_current(self) -> float:
        magnetic_field = generate_random_float(0.01, 0.1)      # B in Tesla
        calibration_factor = generate_random_float(500, 2000)  # Sensor gain K
        current = magnetic_field * calibration_factor          # I = B * K
        print(f"ENTES Ammeter - Magnetic Field: {magnetic_field}T, Calibration Factor: {calibration_factor}, Current: {current}A")
        return current
