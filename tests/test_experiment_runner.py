"""Unit and integration tests for core/experiment_runner.py (ExperimentRunner)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from core.experiment_runner import ExperimentRunner

EXPECTED_DETAILED_COLUMNS = {
    "trial",
    "interception_probability",
    "actual_intercepted_qubits",
    "total_transmitted_qubits",
    "matching_basis_count",
    "discarded_qubit_count",
    "sifted_key_length",
    "verification_sample_size",
    "verification_errors",
    "qber",
    "security_verdict",
    "aborted",
    "final_candidate_key_length",
}

EXPECTED_SUMMARY_COLUMNS = {
    "interception_probability",
    "trials_count",
    "valid_qber_trials",
    "mean_qber",
    "std_qber",
    "min_qber",
    "max_qber",
    "mean_intercepted_qubits",
    "mean_sifted_key_length",
    "mean_verification_sample_size",
    "insecure_trial_percentage",
    "aborted_trial_percentage",
}


class TestExperimentRunner:
    """Tests for Monte Carlo ExperimentRunner."""

    def test_accepts_valid_configuration(self, tmp_path: Path) -> None:
        runner = ExperimentRunner(
            num_qubits=32,
            interception_probabilities=[0.0, 0.5, 1.0],
            trials_per_probability=4,
            sample_fraction=0.25,
            qber_threshold=11.0,
            seed=42,
            output_dir=tmp_path,
        )
        assert runner.num_qubits == 32
        assert runner.interception_probabilities == [0.0, 0.5, 1.0]
        assert runner.trials_per_probability == 4

    def test_invalid_interception_probabilities_rejected(self) -> None:
        with pytest.raises(ValueError):
            ExperimentRunner(interception_probabilities=[])
        with pytest.raises(ValueError):
            ExperimentRunner(interception_probabilities=[-0.1, 0.5])
        with pytest.raises(ValueError):
            ExperimentRunner(interception_probabilities=[0.0, 1.2])
        with pytest.raises(ValueError):
            ExperimentRunner(num_qubits=0)
        with pytest.raises(ValueError):
            ExperimentRunner(trials_per_probability=0)

    def test_executes_correct_trials_and_groups_with_required_columns(
        self, tmp_path: Path
    ) -> None:
        probs = [0.0, 0.5, 1.0]
        runner = ExperimentRunner(
            num_qubits=32,
            interception_probabilities=probs,
            trials_per_probability=3,
            seed=10,
            output_dir=tmp_path,
        )
        result = runner.run_sweep(export=False)
        detailed_df = result["detailed_df"]
        summary_df = result["summary_df"]

        assert result["total_simulations"] == 9
        assert len(detailed_df) == 9
        assert set(detailed_df.columns) == EXPECTED_DETAILED_COLUMNS
        assert len(summary_df) == 3
        assert list(summary_df["interception_probability"]) == probs
        assert set(summary_df.columns) == EXPECTED_SUMMARY_COLUMNS

    def test_summary_statistics_calculated_correctly(self) -> None:
        synthetic_df = pd.DataFrame(
            [
                {
                    "trial": 1,
                    "interception_probability": 0.5,
                    "actual_intercepted_qubits": 10,
                    "total_transmitted_qubits": 20,
                    "matching_basis_count": 12,
                    "discarded_qubit_count": 8,
                    "sifted_key_length": 12,
                    "verification_sample_size": 3,
                    "verification_errors": 0,
                    "qber": 0.0,
                    "security_verdict": "SECURE (WITHIN THE SIMULATOR'S EDUCATIONAL THRESHOLD)",
                    "aborted": False,
                    "final_candidate_key_length": 9,
                },
                {
                    "trial": 2,
                    "interception_probability": 0.5,
                    "actual_intercepted_qubits": 12,
                    "total_transmitted_qubits": 20,
                    "matching_basis_count": 10,
                    "discarded_qubit_count": 10,
                    "sifted_key_length": 10,
                    "verification_sample_size": 2,
                    "verification_errors": 1,
                    "qber": 50.0,
                    "security_verdict": "INSECURE",
                    "aborted": True,
                    "final_candidate_key_length": 0,
                },
            ]
        )
        summary = ExperimentRunner.summarize_results(synthetic_df)
        row = summary.iloc[0]

        assert row["trials_count"] == 2
        assert row["valid_qber_trials"] == 2
        assert row["mean_qber"] == pytest.approx(25.0)
        assert row["std_qber"] == pytest.approx(np.std([0.0, 50.0], ddof=1))
        assert row["min_qber"] == pytest.approx(0.0)
        assert row["max_qber"] == pytest.approx(50.0)
        assert row["mean_intercepted_qubits"] == pytest.approx(11.0)
        assert row["mean_sifted_key_length"] == pytest.approx(11.0)
        assert row["mean_verification_sample_size"] == pytest.approx(2.5)
        assert row["insecure_trial_percentage"] == pytest.approx(50.0)
        assert row["aborted_trial_percentage"] == pytest.approx(50.0)

    def test_csv_files_generated_successfully(self, tmp_path: Path) -> None:
        out_dir = tmp_path / "nested_outputs"
        runner = ExperimentRunner(
            num_qubits=24,
            interception_probabilities=[0.0, 1.0],
            trials_per_probability=2,
            seed=7,
            output_dir=out_dir,
        )
        result = runner.run_sweep(export=True)

        detailed_path = result["detailed_csv_path"]
        summary_path = result["summary_csv_path"]

        assert detailed_path == out_dir / "bb84_experiment_results.csv"
        assert summary_path == out_dir / "bb84_summary_results.csv"
        assert detailed_path.exists()
        assert summary_path.exists()

        loaded_detailed = pd.read_csv(detailed_path)
        loaded_summary = pd.read_csv(summary_path)
        assert len(loaded_detailed) == 4
        assert len(loaded_summary) == 2

    def test_reproducibility_with_fixed_seed(self, tmp_path: Path) -> None:
        r1 = ExperimentRunner(
            num_qubits=32,
            interception_probabilities=[0.0, 0.5],
            trials_per_probability=3,
            seed=1234,
            output_dir=tmp_path,
        ).run_sweep(export=False)

        r2 = ExperimentRunner(
            num_qubits=32,
            interception_probabilities=[0.0, 0.5],
            trials_per_probability=3,
            seed=1234,
            output_dir=tmp_path,
        ).run_sweep(export=False)

        pd.testing.assert_frame_equal(r1["detailed_df"], r2["detailed_df"])
        pd.testing.assert_frame_equal(r1["summary_df"], r2["summary_df"])

    def test_insufficient_qber_values_not_treated_as_zero(
        self, tmp_path: Path
    ) -> None:
        # With num_qubits=2 and sample_fraction=0.25, sifted_key_length <= 2
        # so sample_size == 0 -> QBER must be NaN, not 0.0.
        runner = ExperimentRunner(
            num_qubits=2,
            interception_probabilities=[0.0],
            trials_per_probability=3,
            sample_fraction=0.25,
            seed=99,
            output_dir=tmp_path,
        )
        result = runner.run_sweep(export=False)
        detailed_df = result["detailed_df"]
        summary_df = result["summary_df"]

        assert detailed_df["qber"].isna().all()
        assert (detailed_df["security_verdict"] == "INSUFFICIENT_DATA").all()
        assert detailed_df["aborted"].all()
        assert summary_df.iloc[0]["valid_qber_trials"] == 0
        assert pd.isna(summary_df.iloc[0]["mean_qber"])
        assert summary_df.iloc[0]["insecure_trial_percentage"] == pytest.approx(0.0)
        assert summary_df.iloc[0]["aborted_trial_percentage"] == pytest.approx(100.0)
