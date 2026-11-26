# Ammeter Testing Framework

Automated quality assurance and measurement analysis framework for embedded current measurement systems (Greenlee, ENTES, and CIRCUTOR). Each ammeter emulator runs on a dedicated thread over TCP sockets and responds to current measurement requests.

## Prerequisites & Installed Libraries

* **Python 3.8+**
* **External Dependencies** (listed in `requirements.txt`):
  * `PyYAML` – Installed to parse `config/config.yaml` for configuration-driven testing.
  * `matplotlib` *(optional)* – Used to generate time-series and statistical comparison plots (gracefully skipped if not installed).

Install dependencies:
```sh
pip install -r requirements.txt