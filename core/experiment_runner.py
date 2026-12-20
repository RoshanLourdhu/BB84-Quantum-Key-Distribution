"""
core/experiment_runner.py - Monte Carlo Experiment & Parameter Sweep Runner.

Responsibilities:
- Execute configurable Monte Carlo BB84 simulations across multiple Eve
  interception probabilities using BB84Protocol, sift_keys, and analyze_security.
- Collect per-trial metrics in a Pandas DataFrame, preserving missing QBER
  values (NaN) for insufficient verification samples.
- Compute aggregated statistics per interception probability and export both
  detailed and summary DataFrames to CSV.
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd

from core.bb84_protocol import BB84Protocol
from core.key_sifting import sift_keys
from core.security_analysis import (
    DEFAULT_SAMPLE_FRACTION,
    EDUCATIONAL_QBER_THRESHOLD,
    analyze_security,
)

DEFAULT_NUM_QUBITS = 256
DEFAULT_INTERCEPTION_PROBABILITIES = [0.0, 0.25, 0.50, 0.75, 1.0]
DEFAULT_TRIALS_PER_PROBABILITY = 20


class ExperimentRunner:
    """Runs Monte Carlo BB84 experiments across Eve interception probabilities."""

    def __init__(
        self,
        num_qubits: int = DEFAULT_NUM_QUBITS,
        interception_probabilities: Sequence[float] | None = None,
        trials_per_probability: int = DEFAULT_TRIALS_PER_PROBABILITY,
        sample_fraction: float = DEFAULT_SAMPLE_FRACTION,
        qber_threshold: float = EDUCATIONAL_QBER_THRESHOLD,
        seed: int | None = None,
        output_dir: str | Path = "outputs",
    ) -> None:
        """Initialize and validate Monte Carlo experiment configuration."""
        if num_qubits < 1:
            raise ValueError(f"num_qubits must be >= 1, got {num_qubits!r}.")
        if trials_per_probability < 1:
            raise ValueError(
                f"trials_per_probability must be >= 1, got {trials_per_probability!r}."
            )
        if not (0.0 <= sample_fraction <= 1.0):
            raise ValueError(
                f"sample_fraction must be between 0.0 and 1.0, got {sample_fraction!r}."
            )
        if not (0.0 <= qber_threshold <= 100.0):
            raise ValueError(
                f"qber_threshold must be between 0.0 and 100.0, got {qber_threshold!r}."
            )

        probs = (
            list(DEFAULT_INTERCEPTION_PROBABILITIES)
            if interception_probabilities is None
            else [float(p) for p in interception_probabilities]
        )
        if not probs:
            raise ValueError("interception_probabilities must not be empty.")
        for prob in probs:
            if not (0.0 <= prob <= 1.0):
                raise ValueError(
                    f"Each interception probability must be in [0.0, 1.0], got {prob!r}."
                )

        self.num_qubits = int(num_qubits)
        self.interception_probabilities = probs
        self.trials_per_probability = int(trials_per_probability)
        self.sample_fraction = float(sample_fraction)
        self.qber_threshold = float(qber_threshold)
        self.seed = seed
        self.output_dir = Path(output_dir)

        self.detailed_df: pd.DataFrame = pd.DataFrame()
        self.summary_df: pd.DataFrame = pd.DataFrame()

    @staticmethod
    def summarize_results(detailed_df: pd.DataFrame) -> pd.DataFrame:
        """Compute aggregated statistics per interception probability."""
        if detailed_df.empty:
            return pd.DataFrame()

        summary_rows: list[dict] = []
        for prob, group in detailed_df.groupby(
            "interception_probability", sort=False
        ):
            qber_series = group["qber"].dropna()
            summary_rows.append(
                {
                    "interception_probability": float(prob),
                    "trials_count": int(len(group)),
                    "valid_qber_trials": int(len(qber_series)),
                    "mean_qber": float(qber_series.mean())
                    if not qber_series.empty
                    else np.nan,
                    "std_qber": float(qber_series.std(ddof=1))
                    if len(qber_series) > 1
                    else np.nan,
                    "min_qber": float(qber_series.min())
                    if not qber_series.empty
                    else np.nan,
                    "max_qber": float(qber_series.max())
                    if not qber_series.empty
                    else np.nan,
                    "mean_intercepted_qubits": float(
                        group["actual_intercepted_qubits"].mean()
                    ),
                    "mean_sifted_key_length": float(group["sifted_key_length"].mean()),
                    "mean_verification_sample_size": float(
                        group["verification_sample_size"].mean()
                    ),
                    "insecure_trial_percentage": float(
                        (group["security_verdict"] == "INSECURE").mean() * 100.0
                    ),
                    "aborted_trial_percentage": float(
                        group["aborted"].mean() * 100.0
                    ),
                }
            )

        return pd.DataFrame(summary_rows)

    def export_results(
        self,
        detailed_df: pd.DataFrame,
        summary_df: pd.DataFrame,
        output_dir: str | Path | None = None,
    ) -> tuple[Path, Path]:
        """Export detailed and summary DataFrames to CSV files."""
        target_dir = Path(output_dir) if output_dir is not None else self.output_dir
        target_dir.mkdir(parents=True, exist_ok=True)

        detailed_path = target_dir / "bb84_experiment_results.csv"
        summary_path = target_dir / "bb84_summary_results.csv"

        detailed_df.to_csv(detailed_path, index=False)
        summary_df.to_csv(summary_path, index=False)
        return detailed_path, summary_path

    def run_sweep(self, export: bool = True) -> dict:
        """Execute all Monte Carlo trials, aggregate statistics, and optionally export."""
        total_trials = (
            len(self.interception_probabilities) * self.trials_per_probability
        )
        if self.seed is not None:
            seed_children = np.random.SeedSequence(self.seed).spawn(total_trials * 2)
            seed_iter = iter(int(s.generate_state(1)[0]) for s in seed_children)
        else:
            seed_iter = None

        records: list[dict] = []
        for prob in self.interception_probabilities:
            for trial_num in range(1, self.trials_per_probability + 1):
                proto_seed = next(seed_iter) if seed_iter is not None else None
                sec_seed = next(seed_iter) if seed_iter is not None else None

                proto_res = BB84Protocol(
                    num_qubits=self.num_qubits,
                    interception_rate=prob,
                    seed=proto_seed,
                ).run()

                sift_res = sift_keys(
                    proto_res["alice_bits"],
                    proto_res["alice_bases"],
                    proto_res["bob_bits"],
                    proto_res["bob_bases"],
                )

                sec_res = analyze_security(
                    sift_res["alice_sifted_key"],
                    sift_res["bob_sifted_key"],
                    sample_fraction=self.sample_fraction,
                    qber_threshold=self.qber_threshold,
                    seed=sec_seed,
                )

                qber_val = (
                    float(sec_res["qber"]) if sec_res["qber"] is not None else np.nan
                )
                final_key_len = (
                    len(sec_res["alice_remaining_key"])
                    if not sec_res["aborted"]
                    else 0
                )

                records.append(
                    {
                        "trial": trial_num,
                        "interception_probability": prob,
                        "actual_intercepted_qubits": proto_res["total_intercepted"],
                        "total_transmitted_qubits": proto_res[
                            "total_transmitted_qubits"
                        ],
                        "matching_basis_count": sift_res["sifted_key_length"],
                        "discarded_qubit_count": sift_res["discarded_count"],
                        "sifted_key_length": sift_res["sifted_key_length"],
                        "verification_sample_size": sec_res["num_verification_bits"],
                        "verification_errors": sec_res["num_errors"],
                        "qber": qber_val,
                        "security_verdict": sec_res["security_verdict"],
                        "aborted": bool(sec_res["aborted"]),
                        "final_candidate_key_length": final_key_len,
                    }
                )

        self.detailed_df = pd.DataFrame(records)
        self.summary_df = self.summarize_results(self.detailed_df)

        detailed_path: Path | None = None
        summary_path: Path | None = None
        if export:
            detailed_path, summary_path = self.export_results(
                self.detailed_df, self.summary_df
            )

        return {
            "detailed_df": self.detailed_df,
            "summary_df": self.summary_df,
            "total_simulations": total_trials,
            "detailed_csv_path": detailed_path,
            "summary_csv_path": summary_path,
        }
