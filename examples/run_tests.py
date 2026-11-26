import threading
import time

from Ammeters.Circutor_Ammeter import CircutorAmmeter
from Ammeters.Entes_Ammeter import EntesAmmeter
from Ammeters.Greenlee_Ammeter import GreenleeAmmeter
from src.testing.test_framework import AmmeterTestFramework


# =============================================================================
# Section 1: Emulator Thread Startup
# =============================================================================
def start_emulators(config: dict):
    ammeters_cfg = config.get("ammeters", {})
    greenlee_port = ammeters_cfg.get("greenlee", {}).get("port", 5000)
    entes_port = ammeters_cfg.get("entes", {}).get("port", 5001)
    circutor_port = ammeters_cfg.get("circutor", {}).get("port", 5002)

    threading.Thread(target=lambda: GreenleeAmmeter(greenlee_port).start_server(), daemon=True).start()
    threading.Thread(target=lambda: EntesAmmeter(entes_port).start_server(), daemon=True).start()
    threading.Thread(target=lambda: CircutorAmmeter(circutor_port).start_server(), daemon=True).start()

    # Wait for TCP listen sockets to bind before issuing client requests
    time.sleep(1.0)


# =============================================================================
# Section 2: Test Suite Execution & Reporting
# =============================================================================
def main():
    framework = AmmeterTestFramework("config/config.yaml")
    start_emulators(framework.config)

    ammeter_types = list(framework.config.get("ammeters", {}).keys())
    results = {}

    for ammeter_type in ammeter_types:
        print(f"\n--- Running test for {ammeter_type.upper()} ---")
        results[ammeter_type] = framework.run_test(ammeter_type=ammeter_type)

    print("\n================ RESULTS SUMMARY ================")
    for ammeter_type, result in results.items():
        s = result["statistics"]
        print(
            f"{ammeter_type.upper():10} | Mean: {s.get('mean', 0):7.3f}A | "
            f"Median: {s.get('median', 0):7.3f}A | StdDev: {s.get('std_dev', 0):7.3f}A | "
            f"Min: {s.get('min', 0):6.3f}A | Max: {s.get('max', 0):6.3f}A | CV: {s.get('cv_percent', 0):6.2f}%"
        )

    comparison = framework.compare_ammeters(results)
    print(f"\nMost Reliable Ammeter (Lowest CV): {comparison['most_reliable_ammeter'].upper()}")

    plots = framework.generate_visualizations(results)
    if plots:
        print(f"Generated plots: {plots}")


if __name__ == "__main__":
    main()
