import socket
import time
import random
from abc import ABC, abstractmethod

NotImplementedErrorMsg = "Subclasses must implement this property."


class AmmeterEmulatorBase(ABC):
    """Base TCP server class for ammeter hardware emulators."""

    # =========================================================================
    # Initialization
    # =========================================================================
    def __init__(self, port: int):
        self.port = port
        random.seed(time.time())

    # =========================================================================
    # TCP Socket Server Loop
    # =========================================================================
    def start_server(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            # Allow immediate socket rebinding on consecutive test runs (prevents TIME_WAIT lock)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(('localhost', self.port))
            s.listen()
            print(f"{self.__class__.__name__} is running on port {self.port}")

            while True:
                conn, addr = s.accept()
                with conn:
                    data = conn.recv(1024)
                    if data == self.get_current_command:
                        current = self.measure_current()
                        conn.sendall(str(current).encode('utf-8'))
                    else:
                        # Explicit error payload prevents client from hanging on silent drop
                        conn.sendall(b"ERROR: Invalid command")

    # =========================================================================
    # Device-Specific Interface (Abstract Methods)
    # =========================================================================
    @property
    @abstractmethod
    def get_current_command(self) -> bytes:
        raise NotImplementedError(NotImplementedErrorMsg)

    @abstractmethod
    def measure_current(self) -> float:
        raise NotImplementedError(NotImplementedErrorMsg)
