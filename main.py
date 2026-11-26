import threading
import time

from Ammeters.Circutor_Ammeter import CircutorAmmeter
from Ammeters.Entes_Ammeter import EntesAmmeter
from Ammeters.Greenlee_Ammeter import GreenleeAmmeter
from Ammeters.client import request_current_from_ammeter


# =============================================================================
# Emulator Thread Wrappers
# =============================================================================
def run_greenlee_emulator():
    GreenleeAmmeter(5000).start_server()


def run_entes_emulator():
    EntesAmmeter(5001).start_server()


def run_circutor_emulator():
    CircutorAmmeter(5002).start_server()


# =============================================================================
# Standalone Single-Shot Demo
# =============================================================================
if __name__ == "__main__":
    threading.Thread(target=run_greenlee_emulator, daemon=True).start()
    threading.Thread(target=run_entes_emulator, daemon=True).start()
    threading.Thread(target=run_circutor_emulator, daemon=True).start()

    time.sleep(1.0)

    i_greenlee = request_current_from_ammeter("localhost", 5000, b"MEASURE_GREENLEE -get_measurement")
    i_entes = request_current_from_ammeter("localhost", 5001, b"MEASURE_ENTES -get_data")
    i_circutor = request_current_from_ammeter("localhost", 5002, b"MEASURE_CIRCUTOR -get_measurement -current")

    print(f"\nSingle-shot readings -> Greenlee: {i_greenlee:.4f}A | ENTES: {i_entes:.4f}A | CIRCUTOR: {i_circutor:.4f}A")
