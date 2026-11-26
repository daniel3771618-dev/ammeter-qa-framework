# Design Decisions & Bug Fixes

## 1. Bugs Identified and Fixed in the Original Codebase

During initial setup and code inspection, several blocking issues were identified and resolved to make the emulators and testing infrastructure operational:

1. **Command Protocol Mismatch (`main.py` & `config/config.yaml`):**
   * **Issue:** `main.py` sent truncated commands (`MEASURE_GREENLEE`, `MEASURE_ENTES`, `MEASURE_CIRCUTOR`), whereas the emulators required full command flags (`MEASURE_GREENLEE -get_measurement`, `MEASURE_ENTES -get_data`, and `MEASURE_CIRCUTOR -get_measurement -current`). Additionally, `README.md` and `config.yaml` omitted the `-current` flag for CIRCUTOR.
   * **Fix:** Standardized all command strings across `config/config.yaml`, `main.py`, and the testing framework.

2. **Port Inconsistency (`main.py` vs. `config/config.yaml`):**
   * **Issue:** `README.md` and `config.yaml` defined ports `5000–5002`, while `main.py` initialized the servers on ports `5001–5003`.
   * **Fix:** Uncommented and activated the `ammeters` section in `config/config.yaml` as the single source of truth for host, port, and command mappings.

3. **Socket Port Reuse & Error Feedback (`Ammeters/base_ammeter.py`):**
   * **Issue:** Restarting the emulators consecutively triggered `OSError: [Errno 98/10048] Address already in use` because TCP sockets remained in `TIME_WAIT`. Furthermore, unrecognized commands caused the server to silently close the connection without feedback.
   * **Fix:** Added `s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)` prior to binding, and updated the server to return `b"ERROR: Invalid command"` when receiving malformed requests.

4. **Client Return Value & Socket Timeouts (`Ammeters/client.py`):**
   * **Issue:** `request_current_from_ammeter` only printed responses to stdout instead of returning numeric values, and lacked socket timeout protection against unresponsive servers.
   * **Fix:** Updated the client to parse and return `float` current values, enforce a configurable socket timeout, and raise a dedicated `AmmeterClientError` on connection failures, timeouts, or non-numeric responses.

5. **Incomplete Logger & Framework Skeleton (`src/utils/logger.py`, `src/testing/test_framework.py`):**
   * **Issue:** `TestLogger` instantiated a logger without configuring log levels, formatters, or handlers (`FileHandler` / `StreamHandler`), resulting in no log output. `test_framework.py` also lacked required `Dict` typing imports.
   * **Fix:** Configured dual file and console logging with timestamps, added handler deduplication, and completed the framework implementation.

---

## 2. Architectural & Design Decisions

* **Unified Measurement API & Configuration-Driven Architecture:**
  * Abstracted vendor-specific socket ports and command protocols behind `AmmeterTestFramework` and `config/config.yaml`.
  * Test scripts interact with any device uniformly via `framework.run_test(ammeter_type=...)`, allowing new ammeter types to be integrated solely through configuration and subclassing without modifying test logic.

* **Drift-Compensated Precision Sampling:**
  * Naive `time.sleep(1 / frequency)` loops accumulate timing drift due to TCP socket round-trip latency and processing overhead.
  * Implemented monotonic target scheduling using `time.perf_counter()`, dynamically calculating `sleep_time = target_time - now` before each sample to maintain accurate sampling intervals.

* **Statistical Analysis & Cross-Ammeter Precision Comparison:**
  * Used Python's built-in `statistics` module to minimize external dependencies while computing mean, median, standard deviation, min, and max current values.
  * Added **Coefficient of Variation (`CV% = (std_dev / mean) * 100`)** to normalize dispersion across ammeters operating on different current scales (e.g., milliampere range on CIRCUTOR vs. tens of amperes on ENTES), enabling objective ranking of measurement consistency.

* **Structured Result Archiving & Historical Retrieval:**
  * Every test execution generates a unique UUID (`run_id`) and saves a structured JSON record containing test metadata, sampling configuration, statistical summary, and raw timestamped samples with per-request latency (`latency_ms`).
  * Implemented `load_historical_results()` to retrieve and compare past test runs.

* **Optional Visualization & Dependency Minimization:**
  * Restricted mandatory external dependencies to `PyYAML` (and optional `matplotlib` for plotting). Visualization generation gracefully catches `ImportError` so core testing remains functional in headless or minimal environments.