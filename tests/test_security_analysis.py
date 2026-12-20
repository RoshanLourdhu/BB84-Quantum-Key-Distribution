"""Unit tests for core/security_analysis.py (analyze_security)."""

from __future__ import annotations

import pytest

from core.security_analysis import analyze_security


class TestSecurityAnalysis:
    """Deterministic unit tests for QBER calculation and eavesdropper detection."""

    def test_zero_errors_produce_zero_qber_and_secure_verdict(self) -> None:
        alice_sifted = [0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1, 0]
        bob_sifted = list(alice_sifted)

        result = analyze_security(alice_sifted, bob_sifted, seed=42)

        assert result["num_verification_bits"] == 3  # 25% of 12
        assert result["num_errors"] == 0
        assert result["qber"] == 0.0
        assert result["security_verdict"] == "SECURE (WITHIN THE SIMULATOR'S EDUCATIONAL THRESHOLD)"
        assert result["intrusion_alert"] is False
        assert result["aborted"] is False
        assert len(result["alice_remaining_key"]) == 9
        assert len(result["bob_remaining_key"]) == 9
        assert result["alice_remaining_key"] == result["bob_remaining_key"]

    def test_exact_qber_calculation_and_threshold_boundary(self) -> None:
        # 40 sifted bits -> 25% sample = 10 verification bits.
        # Put 1 error at every position? No, put 1 error at all 40? That's 100%.
        # With fixed seed=1, let's check deterministic indices or uniform error rate:
        # If 1 out of 10 sampled bits differs, QBER = 10.0% (<= 11% -> SECURE).
        alice_sifted = [0] * 40
        bob_sifted = [0] * 40
        # First find which indices seed=1 selects:
        probe = analyze_security(alice_sifted, bob_sifted, seed=1)
        sampled = probe["verification_indices"]
        assert len(sampled) == 10

        # Flip exactly 1 sampled bit -> 1/10 = 10.0% QBER (below 11%).
        bob_one_err = list(bob_sifted)
        bob_one_err[sampled[0]] = 1
        res_secure = analyze_security(alice_sifted, bob_one_err, seed=1)
        assert res_secure["num_errors"] == 1
        assert res_secure["qber"] == pytest.approx(10.0)
        assert res_secure["aborted"] is False
        assert res_secure["intrusion_alert"] is False

        # Flip exactly 2 sampled bits -> 2/10 = 20.0% QBER (above 11%).
        bob_two_err = list(bob_sifted)
        bob_two_err[sampled[0]] = 1
        bob_two_err[sampled[1]] = 1
        res_insecure = analyze_security(alice_sifted, bob_two_err, seed=1)
        assert res_insecure["num_errors"] == 2
        assert res_insecure["qber"] == pytest.approx(20.0)
        assert res_insecure["security_verdict"] == "INSECURE"
        assert res_insecure["intrusion_alert"] is True
        assert res_insecure["aborted"] is True

    def test_verification_bits_excluded_from_remaining_keys(self) -> None:
        # Use alternating pattern and verify exact remaining positions.
        alice_sifted = [i % 2 for i in range(20)]
        bob_sifted = list(alice_sifted)

        result = analyze_security(alice_sifted, bob_sifted, seed=7)
        disclosed_indices = set(result["verification_indices"])
        expected_remaining = [
            bit for idx, bit in enumerate(alice_sifted) if idx not in disclosed_indices
        ]

        assert len(disclosed_indices) == 5
        assert result["alice_remaining_key"] == expected_remaining
        assert result["bob_remaining_key"] == expected_remaining
        assert len(result["alice_remaining_key"]) == 15

    def test_insecure_simulation_does_not_expose_usable_keys(self) -> None:
        alice_sifted = [0] * 20
        bob_sifted = [1] * 20  # 100% error rate

        result = analyze_security(alice_sifted, bob_sifted, seed=3)

        assert result["qber"] == pytest.approx(100.0)
        assert result["security_verdict"] == "INSECURE"
        assert result["intrusion_alert"] is True
        assert result["aborted"] is True
        assert result["alice_remaining_key"] == []
        assert result["bob_remaining_key"] == []

    def test_empty_or_insufficient_samples_handled_safely(self) -> None:
        empty_res = analyze_security([], [], seed=1)
        assert empty_res["num_verification_bits"] == 0
        assert empty_res["qber"] is None
        assert empty_res["security_verdict"] == "INSUFFICIENT_DATA"
        assert empty_res["aborted"] is True
        assert empty_res["alice_remaining_key"] == []
        assert empty_res["bob_remaining_key"] == []

        # 3 bits * 0.25 = 0 verification bits -> insufficient for verification
        short_res = analyze_security([0, 1, 0], [0, 1, 0], seed=1)
        assert short_res["num_verification_bits"] == 0
        assert short_res["qber"] is None
        assert short_res["security_verdict"] == "INSUFFICIENT_DATA"
        assert short_res["aborted"] is True
        assert short_res["alice_remaining_key"] == []
        assert short_res["bob_remaining_key"] == []

    def test_reproducibility_with_fixed_seed(self) -> None:
        alice_sifted = [i % 2 for i in range(40)]
        bob_sifted = [i % 2 for i in range(40)]

        r1 = analyze_security(alice_sifted, bob_sifted, seed=55)
        r2 = analyze_security(alice_sifted, bob_sifted, seed=55)

        assert r1 == r2

    def test_invalid_inputs_raise(self) -> None:
        with pytest.raises(ValueError):
            analyze_security([0, 1], [0])
        with pytest.raises(ValueError):
            analyze_security([0, 1, 0, 1], [0, 1, 0, 1], sample_fraction=1.5)
        with pytest.raises(ValueError):
            analyze_security([0, 1, 0, 1], [0, 1, 0, 1], qber_threshold=-1.0)
