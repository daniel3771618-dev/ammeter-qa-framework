from Ammeters.base_ammeter import AmmeterEmulatorBase
from src.utils.Utils import generate_random_float


class CircutorAmmeter(AmmeterEmulatorBase):
    """CIRCUTOR ammeter emulator using Rogowski coil voltage integration."""

    # =========================================================================
    # Protocol Definition
    # =========================================================================
    @property
    def get_current_command(self) -> bytes:
        return b'MEASURE_CIRCUTOR -get_measurement -current'

    # =========================================================================
    # Measurement Simulation (Rogowski Integration)
    # =========================================================================
    def measure_current(self) -> float:
        num_samples = 10
        time_step = generate_random_float(0.001, 0.01)  # dt in seconds (1ms - 10ms)
        voltages = [generate_random_float(0.1, 1.0) for _ in range(num_samples)]

        print(f"CIRCUTOR Ammeter - Voltages: {voltages}, Time Step: {time_step}s")
        # Numerical integration: I = sum(V_i * dt)
        current = sum(v * time_step for v in voltages)
        print(f"Current: {current}A")
        return current
