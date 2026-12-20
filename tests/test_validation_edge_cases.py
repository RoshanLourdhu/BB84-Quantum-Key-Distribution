"""Validation & boundary-case regression tests for Stage 9."""

from __future__ import annotations

import pytest

import app
from core.security_analysis import analyze_security


class TestSecurityBoundaryCases:
    """Explicit boundary checks for security_analysis.analyze_security."""

    def test_qber_exactly_at_11_percent_threshold_is_not_aborted(self) -> None:
        # 400 sifted bits * 0.25 = 100 verification bits.
        # Flip 11 out of 100 sampled bits -> QBER == 11.0% (strict > 11.0 does not abort).
        alice_sifted = [0] * 400
        bob_sifted = [0] * 400
        probe = analyze_security(alice_sifted, bob_sifted, sample_fraction=0.25, seed=10)
        sampled = probe["verification_indices"]
        assert len(sampled) == 100

        for idx in sampled[:11]:
            bob_sifted[idx] = 1

        res = analyze_security(alice_sifted, bob_sifted, sample_fraction=0.25, seed=10)
        assert res["num_errors"] == 11
        assert res["qber"] == pytest.approx(11.0)
        assert res["aborted"] is False
        assert res["intrusion_alert"] is False
        assert res["security_verdict"] == "SECURE (WITHIN THE SIMULATOR'S EDUCATIONAL THRESHOLD)"
        assert len(res["alice_remaining_key"]) == 300

    def test_sample_fraction_zero_returns_insufficient_data(self) -> None:
        res = analyze_security([0, 1, 0, 1], [0, 1, 0, 1], sample_fraction=0.0, seed=1)
        assert res["num_verification_bits"] == 0
        assert res["qber"] is None
        assert res["security_verdict"] == "INSUFFICIENT_DATA"
        assert res["aborted"] is True
        assert res["alice_remaining_key"] == []
        assert res["bob_remaining_key"] == []

    def test_sample_fraction_one_discloses_all_bits_and_leaves_empty_key(self) -> None:
        alice_sifted = [0, 1, 1, 0, 1, 0, 0, 1]
        bob_sifted = list(alice_sifted)
        res = analyze_security(alice_sifted, bob_sifted, sample_fraction=1.0, seed=2)

        assert res["num_verification_bits"] == 8
        assert res["num_errors"] == 0
        assert res["qber"] == 0.0
        assert res["aborted"] is False
        assert res["alice_remaining_key"] == []
        assert res["bob_remaining_key"] == []


class TestDashboardConfigurations:
    """Integration checks across required dashboard simulation configurations."""

    @pytest.mark.parametrize("rate", [0.0, 0.25, 0.50, 1.0])
    def test_live_simulation_across_interception_rates(self, rate: float) -> None:
        res = app.run_live_simulation(
            num_qubits=64,
            interception_rate=rate,
            sample_fraction=0.25,
            qber_threshold=11.0,
            seed=42,
        )
        assert res["protocol"]["total_transmitted_qubits"] == 64
        assert res["sifting"]["sifted_key_length"] > 0
        assert res["security"]["qber"] is not None

    def test_small_qubit_count_and_different_seeds(self) -> None:
        small = app.run_live_simulation(
            num_qubits=2,
            interception_rate=0.0,
            sample_fraction=0.25,
            qber_threshold=11.0,
            seed=1,
        )
        assert small["security"]["security_verdict"] == "INSUFFICIENT_DATA"
        assert small["security"]["qber"] is None

        r1 = app.run_live_simulation(64, 0.5, 0.25, 11.0, seed=101)
        r2 = app.run_live_simulation(64, 0.5, 0.25, 11.0, seed=202)
        assert r1["protocol"]["alice_bits"] != r2["protocol"]["alice_bits"]
