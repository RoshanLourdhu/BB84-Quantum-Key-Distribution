"""Unit and integration tests for Stage 1 (Alice) and Stage 2 (Bob)."""

from __future__ import annotations

import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from quantum.alice import Alice
from quantum.bob import Bob
from quantum.circuit_builder import BB84CircuitBuilder


class TestAlice:
    """Tests for Alice's random bit/basis generation and state preparation."""

    def test_invalid_num_qubits_raises(self) -> None:
        with pytest.raises(ValueError):
            Alice(num_qubits=0)
        with pytest.raises(ValueError):
            Alice(num_qubits=-5)

    def test_random_bit_generation(self) -> None:
        alice = Alice(num_qubits=100, seed=42)
        bits, _ = alice.generate_bits_and_bases()

        assert len(bits) == 100
        assert all(isinstance(b, int) and b in (0, 1) for b in bits)
        assert 0 in bits and 1 in bits

    def test_random_basis_generation(self) -> None:
        alice = Alice(num_qubits=100, seed=42)
        _, bases = alice.generate_bits_and_bases()

        assert len(bases) == 100
        assert all(b in ("Z", "X") for b in bases)
        assert "Z" in bases and "X" in bases

    def test_prepare_states_requires_bits_and_bases(self) -> None:
        alice = Alice(num_qubits=5)
        with pytest.raises(RuntimeError):
            alice.prepare_states()

    def test_z_basis_state_preparation(self) -> None:
        builder = BB84CircuitBuilder()

        qc_zero = builder.prepare_state_circuit(bit=0, basis="Z")
        assert isinstance(qc_zero, QuantumCircuit)
        assert [inst.operation.name for inst in qc_zero.data] == []
        assert Statevector.from_instruction(qc_zero).equiv(Statevector.from_label("0"))

        qc_one = builder.prepare_state_circuit(bit=1, basis="Z")
        assert [inst.operation.name for inst in qc_one.data] == ["x"]
        assert Statevector.from_instruction(qc_one).equiv(Statevector.from_label("1"))

    def test_x_basis_state_preparation(self) -> None:
        builder = BB84CircuitBuilder()

        qc_plus = builder.prepare_state_circuit(bit=0, basis="X")
        assert [inst.operation.name for inst in qc_plus.data] == ["h"]
        assert Statevector.from_instruction(qc_plus).equiv(Statevector.from_label("+"))

        qc_minus = builder.prepare_state_circuit(bit=1, basis="X")
        assert [inst.operation.name for inst in qc_minus.data] == ["x", "h"]
        assert Statevector.from_instruction(qc_minus).equiv(Statevector.from_label("-"))

    def test_prepare_qubits_returns_consistent_outputs(self) -> None:
        alice = Alice(num_qubits=16, seed=7)
        bits, bases, circuits = alice.prepare_qubits()

        assert len(bits) == 16
        assert len(bases) == 16
        assert len(circuits) == 16
        assert alice.bits == bits
        assert alice.bases == bases
        assert alice.circuits == circuits


class TestBob:
    """Tests for Bob's basis generation and AerSimulator measurement."""

    def test_invalid_num_qubits_raises(self) -> None:
        with pytest.raises(ValueError):
            Bob(num_qubits=0)

    def test_independent_random_basis_generation(self) -> None:
        alice = Alice(num_qubits=100, seed=10)
        bob = Bob(num_qubits=100, seed=20)

        _, alice_bases = alice.generate_bits_and_bases()
        bob_bases = bob.generate_measurement_bases()

        assert len(bob_bases) == 100
        assert all(b in ("Z", "X") for b in bob_bases)
        assert "Z" in bob_bases and "X" in bob_bases
        assert bob_bases != alice_bases

    def test_measurement_circuit_gates_for_z_and_x(self) -> None:
        builder = BB84CircuitBuilder()
        prepared = builder.prepare_state_circuit(bit=0, basis="Z")

        z_measured = builder.measure_circuit(prepared, "Z")
        assert [inst.operation.name for inst in z_measured.data] == ["measure"]

        x_measured = builder.measure_circuit(prepared, "X")
        assert [inst.operation.name for inst in x_measured.data] == ["h", "measure"]

    def test_matching_bases_reproduce_alice_bits(self) -> None:
        num_qubits = 80
        alice = Alice(num_qubits=num_qubits, seed=123)
        bob = Bob(num_qubits=num_qubits, seed=456)

        alice_bits, alice_bases, circuits = alice.prepare_qubits()
        bob_bits, bob_bases = bob.measure_qubits(circuits)

        assert len(bob_bits) == num_qubits
        assert len(bob_bases) == num_qubits
        assert all(b in (0, 1) for b in bob_bits)

        matched_indices = [
            i for i in range(num_qubits) if alice_bases[i] == bob_bases[i]
        ]
        assert len(matched_indices) > 0
        for idx in matched_indices:
            assert bob_bits[idx] == alice_bits[idx]

    def test_different_bases_produce_probabilistic_outcomes(self) -> None:
        num_qubits = 200
        alice = Alice(num_qubits=num_qubits, seed=99)
        alice_bits, alice_bases, circuits = alice.prepare_qubits()

        # Force Bob to always choose the opposite basis of Alice.
        opposite_bases = ["X" if b == "Z" else "Z" for b in alice_bases]
        bob = Bob(num_qubits=num_qubits, seed=100)
        bob_bits, returned_bases = bob.measure_qubits(circuits, bases=opposite_bases)

        assert returned_bases == opposite_bases
        mismatches = sum(a != b for a, b in zip(alice_bits, bob_bits))
        mismatch_rate = mismatches / num_qubits

        # Quantum mechanics predicts ~50% mismatch rate when bases differ.
        assert 0.30 <= mismatch_rate <= 0.70
        assert 0 in bob_bits and 1 in bob_bits
