from socket import socket, AF_INET, SOCK_STREAM, timeout


class AmmeterClientError(Exception):
    """Raised on socket timeout, connection refusal, or malformed device response."""
    pass


# =============================================================================
# TCP Measurement Client
# =============================================================================
def request_current_from_ammeter(host: str, port: int, command: bytes, timeout_sec: float = 2.0) -> float:
    """Sends a command frame over TCP and parses the returned current reading (in Amperes)."""
    try:
        with socket(AF_INET, SOCK_STREAM) as s:
            # Bound blocking calls so an unresponsive emulator cannot stall the test runner
            s.settimeout(timeout_sec)
            s.connect((host, port))
            s.sendall(command)
            data = s.recv(1024)

            if not data:
                raise AmmeterClientError(f"Empty payload from {host}:{port} (connection closed by peer).")

            response = data.decode('utf-8').strip()
            return float(response)

    except timeout:
        raise AmmeterClientError(f"Socket timeout after {timeout_sec}s while polling {host}:{port}.")
    except ConnectionRefusedError:
        raise AmmeterClientError(f"Connection refused on {host}:{port}. Verify emulator thread is active.")
    except ValueError as e:
        raise AmmeterClientError(f"Failed to parse float from {host}:{port} payload: {e}")
