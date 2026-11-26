import threading
import time
import unittest

from Ammeters.Greenlee_Ammeter import GreenleeAmmeter
from Ammeters.client import request_current_from_ammeter, AmmeterClientError
from src.testing.test_framework import AmmeterTestFramework


class TestAmmeterErrorHandling(unittest.TestCase):
    """Edge-case and fault-injection tests for client and framework validation."""

    # =========================================================================
    # Test Fixture Setup
    # =========================================================================
    def setUp(self):
        self.framework = AmmeterTestFramework("config/config.yaml")

    # =========================================================================
    # Configuration & Parameter Validation Tests
    # =========================================================================
    def test_unsupported_ammeter_type(self):
        with self.assertRaises(ValueError):
            self.framework.run_test(ammeter_type="fluke_unknown")

    def test_invalid_sampling_frequency(self):
        with self.assertRaises(ValueError):
            self.framework.collect_samples(ammeter_type="greenlee", frequency_hz=0)

    # =========================================================================
    # Network & Protocol Fault Tests
    # =========================================================================
    def test_connection_refused_on_closed_port(self):
        with self.assertRaises(AmmeterClientError):
            request_current_from_ammeter("localhost", 5999, b"MEASURE_GREENLEE -get_measurement", timeout_sec=0.5)

    def test_invalid_command_response(self):
        # Spin up a local emulator on a dedicated test port to verify protocol error handling
        test_port = 5099
        threading.Thread(target=lambda: GreenleeAmmeter(test_port).start_server(), daemon=True).start()
        time.sleep(0.3)

        with self.assertRaises(AmmeterClientError):
            request_current_from_ammeter("localhost", test_port, b"INVALID_COMMAND", timeout_sec=1.0)


if __name__ == "__main__":
    unittest.main()
