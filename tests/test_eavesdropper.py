"""Unit and statistical tests for Stage 3 (Eve - Intercept-and-Resend)."""

from __future__ import annotations

import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from quantum.alice import Alice
from quantum.bob import Bob
from quantum.eve import Eve


class TestEve:
    """Tests for Eve's intercept-and-resend attack behaviour."""

    def test_invalid_interception_rate_raises(self) -> None:
        with pytest.raises(ValueError):
            Eve(interception_rate=-0.1)
        with pytest.raises(ValueError):
            Eve(interception_rate=1.1)

    def test_zero_percent_interception_intercepts_nothing(self) -> None:
        alice = Alice(num_qubits=40, seed=11)
        _, _, circuits = alice.prepare_qubits()

        eve = Eve(interception_rate=0.0, seed=22)
        forwarded = eve.intercept_and_resend(circuits)

        assert eve.total_intercepted == 0
        assert eve.intercepted_indices == []
        assert eve.interception_decisions == [False] * 40
        assert all(b is None for b in eve.bases)
        assert all(bit is None for bit in eve.intercepted_bits)
        assert all(rc is None for rc in eve.replacement_circuits)
        assert len(forwarded) == 40
        for orig, out in zip(circuits, forwarded):
            assert Statevector.from_instruction(orig).equiv(
                Statevector.from_instruction(out)
            )

    def test_hundred_percent_interception_intercepts_all(self) -> None:
        alice = Alice(num_qubits=40, seed=11)
        _, _, circuits = alice.prepare_qubits()

        eve = Eve(interception_rate=1.0, seed=33)
        forwarded = eve.intercept_and_resend(circuits)

        assert eve.total_intercepted == 40
        assert eve.intercepted_indices == list(range(40))
        assert eve.interception_decisions == [True] * 40
        assert len(forwarded) == 40

    def test_eve_records_valid_bases_outcomes_and_replacements(self) -> None:
        alice = Alice(num_qubits=60, seed=5)
        _, _, circuits = alice.prepare_qubits()

        eve = Eve(interception_rate=1.0, seed=6)
        forwarded = eve.intercept_and_resend(circuits)

        assert all(b in ("Z", "X") for b in eve.bases)
        assert "Z" in eve.bases and "X" in eve.bases
        assert all(isinstance(bit, int) and bit in (0, 1) for bit in eve.intercepted_bits)

        label_map = {
            (0, "Z"): "0",
            (1, "Z"): "1",
            (0, "X"): "+",
            (1, "X"): "-",
        }
        for idx, out_qc in enumerate(forwarded):
            assert isinstance(out_qc, QuantumCircuit)
            assert eve.replacement_circuits[idx] is out_qc
            expected_label = label_map[(eve.intercepted_bits[idx], eve.bases[idx])]
            assert Statevector.from_instruction(out_qc).equiv(
                Statevector.from_label(expected_label)
            )

    def test_non_intercepted_states_remain_unchanged(self) -> None:
        alice = Alice(num_qubits=80, seed=7)
        _, _, circuits = alice.prepare_qubits()

        eve = Eve(interception_rate=0.5, seed=8)
        forwarded = eve.intercept_and_resend(circuits)

        assert 0 < eve.total_intercepted < 80
        for idx, intercepted in enumerate(eve.interception_decisions):
            if not intercepted:
                assert eve.bases[idx] is None
                assert eve.intercepted_bits[idx] is None
                assert eve.replacement_circuits[idx] is None
                assert Statevector.from_instruction(circuits[idx]).equiv(
                    Statevector.from_instruction(forwarded[idx])
                )

    def test_full_intercept_and_resend_trends_toward_25_percent_qber(self) -> None:
        num_qubits = 400
        alice = Alice(num_qubits=num_qubits, seed=101)
        alice_bits, alice_bases, circuits = alice.prepare_qubits()

        eve = Eve(interception_rate=1.0, seed=202)
        intercepted_circuits = eve.intercept_and_resend(circuits)

        bob = Bob(num_qubits=num_qubits, seed=303)
        bob_bits, bob_bases = bob.measure_qubits(intercepted_circuits)

        matched_indices = [
            i for i in range(num_qubits) if alice_bases[i] == bob_bases[i]
        ]
        assert len(matched_indices) > 100

        errors = sum(
            1 for i in matched_indices if alice_bits[i] != bob_bits[i]
        )
        qber = errors / len(matched_indices)

        # Theoretical QBER for full intercept-and-resend is 25% (0.25).
        assert 0.15 <= qber <= 0.35
