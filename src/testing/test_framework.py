import json
import os
import statistics
import time
import uuid
from datetime import datetime
from typing import Dict, List, Optional

from Ammeters.client import request_current_from_ammeter, AmmeterClientError
from src.utils.config import load_config
from src.utils.logger import TestLogger


class AmmeterTestFramework:
    """Unified test harness for ammeter sampling, statistical evaluation, and archiving."""

    # =========================================================================
    # Section 1: Initialization & Configuration Binding
    # =========================================================================
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = load_config(config_path)
        self.logger = TestLogger("AmmeterFramework")

        rm_cfg = self.config.get("result_management", {})
        self.results_dir = rm_cfg.get("storage_dir", "results/runs")
        self.save_raw_samples = rm_cfg.get("save_raw_samples", True)
        os.makedirs(self.results_dir, exist_ok=True)

    def _get_ammeter_connection_info(self, ammeter_type: str) -> Dict:
        key = ammeter_type.lower()
        ammeters_cfg = self.config.get("ammeters", {})
        if key not in ammeters_cfg:
            raise ValueError(f"Unsupported ammeter '{ammeter_type}'. Configured: {list(ammeters_cfg.keys())}")

        spec = ammeters_cfg[key]
        return {
            "host": spec.get("host", "localhost"),
            "port": int(spec["port"]),
            "command": spec["command"].encode("utf-8"),
            "method": spec.get("method", "Unknown")
        }

    # =========================================================================
    # Section 2: Drift-Compensated Data Acquisition
    # =========================================================================
    def collect_samples(
        self,
        ammeter_type: str,
        num_measurements: Optional[int] = None,
        duration_sec: Optional[float] = None,
        frequency_hz: Optional[float] = None
    ) -> List[Dict]:
        """Polls an ammeter by sample count or fixed duration while compensating for TCP latency."""
        sampling_cfg = self.config.get("testing", {}).get("sampling", {})

        count = num_measurements if num_measurements is not None else sampling_cfg.get("measurements_count")
        duration = duration_sec if duration_sec is not None else sampling_cfg.get("total_duration_seconds")
        freq = frequency_hz if frequency_hz is not None else sampling_cfg.get("sampling_frequency_hz", 5.0)

        if count is None and duration is None:
            count = 10
        if freq is None or freq <= 0:
            raise ValueError("Sampling frequency must be strictly positive (> 0 Hz).")

        conn_info = self._get_ammeter_connection_info(ammeter_type)
        interval = 1.0 / freq
        samples = []

        # Use monotonic clock to prevent cumulative phase drift across TCP round-trips
        start_time = time.perf_counter()
        sample_index = 0

        self.logger.info(
            f"Sampling {ammeter_type.upper()} on port {conn_info['port']} | "
            f"Freq: {freq}Hz | Count: {count} | Duration: {duration}s"
        )

        while True:
            elapsed = time.perf_counter() - start_time
            if count is not None and sample_index >= count:
                break
            if duration is not None and elapsed >= duration:
                break

            # Schedule against absolute target timestamp rather than fixed sleep(interval)
            target_time = start_time + (sample_index * interval)
            sleep_time = target_time - time.perf_counter()
            if sleep_time > 0:
                time.sleep(sleep_time)

            try:
                req_start = time.perf_counter()
                current_val = request_current_from_ammeter(
                    host=conn_info["host"],
                    port=conn_info["port"],
                    command=conn_info["command"]
                )
                latency_ms = (time.perf_counter() - req_start) * 1000

                samples.append({
                    "sample_index": sample_index + 1,
                    "timestamp": datetime.now().isoformat(),
                    "elapsed_sec": round(time.perf_counter() - start_time, 4),
                    "current_amp": current_val,
                    "latency_ms": round(latency_ms, 2)
                })
            except AmmeterClientError as e:
                self.logger.error(f"Sample {sample_index + 1} failed for {ammeter_type}: {e}")

            sample_index += 1

        return samples

    # =========================================================================
    # Section 3: Statistical Analysis & Cross-Device Comparison
    # =========================================================================
    def analyze_results(self, samples: List[Dict]) -> Dict:
        values = [s["current_amp"] for s in samples]
        if not values:
            return {"sample_count": 0, "error": "No valid samples collected"}

        requested_metrics = self.config.get("analysis", {}).get(
            "statistical_metrics", ["mean", "median", "std_dev", "min", "max", "cv_percent"]
        )

        mean_val = statistics.mean(values)
        std_dev = statistics.stdev(values) if len(values) > 1 else 0.0
        # Coefficient of Variation normalizes dispersion across different current scales (mA vs. A)
        cv_percent = (std_dev / mean_val * 100) if mean_val != 0 else 0.0

        all_metrics = {
            "sample_count": len(values),
            "mean": round(mean_val, 4),
            "median": round(statistics.median(values), 4),
            "std_dev": round(std_dev, 4),
            "min": round(min(values), 4),
            "max": round(max(values), 4),
            "cv_percent": round(cv_percent, 2)
        }

        summary = {"sample_count": len(values)}
        for m in requested_metrics:
            if m in all_metrics:
                summary[m] = all_metrics[m]
        return summary

    def compare_ammeters(self, results: Dict[str, Dict]) -> Dict:
        ranking = []
        for ammeter, data in results.items():
            stats = data.get("statistics", {})
            if "cv_percent" in stats:
                ranking.append({
                    "ammeter": ammeter,
                    "mean": stats.get("mean"),
                    "std_dev": stats.get("std_dev"),
                    "cv_percent": stats.get("cv_percent")
                })

        ranking.sort(key=lambda x: x["cv_percent"])
        return {
            "most_reliable_ammeter": ranking[0]["ammeter"] if ranking else None,
            "ranking_by_precision": ranking
        }

    # =========================================================================
    # Section 4: Test Execution & Result Archiving
    # =========================================================================
    def save_result(self, test_record: Dict) -> str:
        run_id = test_record["run_id"]
        ammeter = test_record["metadata"]["ammeter_type"]
        file_path = os.path.join(self.results_dir, f"{ammeter}_{run_id}.json")

        record_to_save = dict(test_record)
        if not self.save_raw_samples:
            record_to_save.pop("samples", None)

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(record_to_save, f, indent=4)

        self.logger.info(f"Archived run {run_id} to {file_path}")
        return file_path

    def load_historical_results(self, ammeter_type: Optional[str] = None) -> List[Dict]:
        records = []
        if not os.path.exists(self.results_dir):
            return records

        for filename in sorted(os.listdir(self.results_dir)):
            if not filename.endswith(".json"):
                continue
            if ammeter_type and not filename.startswith(ammeter_type.lower()):
                continue
            with open(os.path.join(self.results_dir, filename), "r", encoding="utf-8") as f:
                records.append(json.load(f))
        return records

    def run_test(
        self,
        ammeter_type: str,
        num_measurements: Optional[int] = None,
        duration_sec: Optional[float] = None,
        frequency_hz: Optional[float] = None
    ) -> Dict:
        run_id = str(uuid.uuid4())[:8]
        conn_info = self._get_ammeter_connection_info(ammeter_type)
        sampling_cfg = self.config.get("testing", {}).get("sampling", {})

        samples = self.collect_samples(ammeter_type, num_measurements, duration_sec, frequency_hz)
        stats = self.analyze_results(samples)

        test_record = {
            "run_id": run_id,
            "metadata": {
                "ammeter_type": ammeter_type.lower(),
                "port": conn_info["port"],
                "measurement_method": conn_info["method"],
                "timestamp": datetime.now().isoformat(),
                "sampling_parameters": {
                    "measurements_count": num_measurements or sampling_cfg.get("measurements_count"),
                    "total_duration_seconds": duration_sec or sampling_cfg.get("total_duration_seconds"),
                    "sampling_frequency_hz": frequency_hz or sampling_cfg.get("sampling_frequency_hz")
                }
            },
            "statistics": stats,
            "samples": samples
        }

        self.save_result(test_record)
        return test_record

    # =========================================================================
    # Section 5: Optional Plotting (Graceful Fallback if matplotlib Absent)
    # =========================================================================
    def generate_visualizations(self, results: Dict[str, Dict]) -> List[str]:
        viz_cfg = self.config.get("analysis", {}).get("visualization", {})
        if not viz_cfg.get("enabled", False):
            return []

        try:
            import matplotlib.pyplot as plt
        except ImportError:
            self.logger.warning("matplotlib not installed; skipping visualization.")
            return []

        output_dir = viz_cfg.get("output_dir", "results/plots")
        plot_types = viz_cfg.get("plot_types", [])
        os.makedirs(output_dir, exist_ok=True)
        saved_plots = []
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if "time_series" in plot_types:
            plt.figure(figsize=(10, 5))
            for ammeter, record in results.items():
                samples = record.get("samples", [])
                if samples:
                    times = [s["elapsed_sec"] for s in samples]
                    currents = [s["current_amp"] for s in samples]
                    plt.plot(times, currents, marker='o', label=ammeter.upper())
            plt.title("Current Measurements Over Time")
            plt.xlabel("Elapsed Time (s)")
            plt.ylabel("Current (A)")
            plt.legend()
            plt.grid(True)
            path = os.path.join(output_dir, f"time_series_{timestamp}.png")
            plt.savefig(path)
            plt.close()
            saved_plots.append(path)

        if "comparison_bar" in plot_types:
            names = [k.upper() for k in results.keys()]
            means = [results[k]["statistics"].get("mean", 0) for k in results.keys()]
            stds = [results[k]["statistics"].get("std_dev", 0) for k in results.keys()]

            plt.figure(figsize=(8, 5))
            plt.bar(names, means, yerr=stds, capsize=5, color=['#2b5c8f', '#388e3c', '#d32f2f'])
            plt.title("Mean Current & Standard Deviation by Ammeter")
            plt.ylabel("Current (A)")
            plt.grid(axis='y')
            path = os.path.join(output_dir, f"comparison_bar_{timestamp}.png")
            plt.savefig(path)
            plt.close()
            saved_plots.append(path)

        return saved_plots
