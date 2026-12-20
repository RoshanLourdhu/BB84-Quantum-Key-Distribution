"""Integration tests for core/bb84_protocol.py (BB84Protocol)."""

from __future__ import annotations

import pytest

from core.bb84_protocol import BB84Protocol

EXPECTED_KEYS = {
    "total_transmitted_qubits",
    "interception_rate",
    "alice_bits",
    "alice_bases",
    "bob_bases",
    "bob_bits",
    "eve_interception_decisions",
    "eve_intercepted_indices",
    "eve_bases",
    "eve_outcomes",
    "total_intercepted",
}


class TestBB84Protocol:
    """Tests for end-to-end BB84Protocol coordination."""

    def test_invalid_parameters_raise(self) -> None:
        with pytest.raises(ValueError):
            BB84Protocol(num_qubits=0)
        with pytest.raises(ValueError):
            BB84Protocol(num_qubits=10, interception_rate=1.5)

    def test_complete_communication_without_eve(self) -> None:
        protocol = BB84Protocol(num_qubits=64, interception_rate=0.0, seed=10)
        result = protocol.run()

        assert set(result.keys()) == EXPECTED_KEYS
        assert result["total_transmitted_qubits"] == 64
        assert result["interception_rate"] == 0.0
        assert result["total_intercepted"] == 0
        assert result["eve_intercepted_indices"] == []
        assert result["eve_interception_decisions"] == [False] * 64
        assert all(b is None for b in result["eve_bases"])
        assert all(o is None for o in result["eve_outcomes"])

        for i in range(64):
            if result["alice_bases"][i] == result["bob_bases"][i]:
                assert result["bob_bits"][i] == result["alice_bits"][i]

    def test_complete_communication_with_eve(self) -> None:
        protocol = BB84Protocol(num_qubits=120, interception_rate=1.0, seed=20)
        result = protocol.run()

        assert set(result.keys()) == EXPECTED_KEYS
        assert result["total_transmitted_qubits"] == 120
        assert result["interception_rate"] == 1.0
        assert result["total_intercepted"] == 120
        assert result["eve_intercepted_indices"] == list(range(120))
        assert all(b in ("Z", "X") for b in result["eve_bases"])
        assert all(o in (0, 1) for o in result["eve_outcomes"])

    def test_correct_number_of_transmitted_qubits(self) -> None:
        for n in (1, 16, 50):
            result = BB84Protocol(num_qubits=n, interception_rate=0.5, seed=7).run()
            assert result["total_transmitted_qubits"] == n
            assert len(result["alice_bits"]) == n
            assert len(result["alice_bases"]) == n
            assert len(result["bob_bases"]) == n
            assert len(result["bob_bits"]) == n
            assert len(result["eve_interception_decisions"]) == n
            assert len(result["eve_bases"]) == n
            assert len(result["eve_outcomes"]) == n

    def test_reproducible_runs_with_fixed_seed(self) -> None:
        r1 = BB84Protocol(num_qubits=80, interception_rate=0.5, seed=999).run()
        r2 = BB84Protocol(num_qubits=80, interception_rate=0.5, seed=999).run()

        assert r1 == r2
