"""Unit and integration tests for Stage 4 (QuantumChannel)."""

from __future__ import annotations

import pytest
from qiskit.quantum_info import Statevector

from quantum.alice import Alice
from quantum.bob import Bob
from quantum.eve import Eve
from quantum.quantum_channel import QuantumChannel


class TestQuantumChannel:
    """Tests for QuantumChannel transmission and metadata tracking."""

    def test_invalid_rates_raise(self) -> None:
        with pytest.raises(ValueError):
            QuantumChannel(interception_rate=-0.5)
        with pytest.raises(ValueError):
            QuantumChannel(interception_rate=1.5)
        with pytest.raises(ValueError):
            QuantumChannel(noise_rate=-0.1)
        with pytest.raises(ValueError):
            QuantumChannel(noise_rate=1.2)

    def test_channel_preserves_number_and_order_of_qubits(self) -> None:
        num_qubits = 50
        alice = Alice(num_qubits=num_qubits, seed=12)
        _, _, circuits = alice.prepare_qubits()

        channel = QuantumChannel(interception_rate=0.0)
        transmitted = channel.transmit(circuits)

        assert len(transmitted) == num_qubits
        for orig, recv in zip(circuits, transmitted):
            assert Statevector.from_instruction(orig).equiv(
                Statevector.from_instruction(recv)
            )
        assert channel.transmission_metadata["num_qubits"] == num_qubits
        assert channel.transmission_metadata["eve_present"] is False
        assert channel.transmission_metadata["total_intercepted"] == 0

    def test_channel_preserves_order_with_partial_interception(self) -> None:
        num_qubits = 60
        alice = Alice(num_qubits=num_qubits, seed=15)
        _, _, circuits = alice.prepare_qubits()

        eve = Eve(interception_rate=0.5, seed=16)
        channel = QuantumChannel(eve=eve)
        transmitted = channel.transmit(circuits)

        assert len(transmitted) == num_qubits
        assert channel.transmission_metadata["eve_present"] is True
        assert channel.transmission_metadata["total_intercepted"] == eve.total_intercepted

        for idx, intercepted in enumerate(eve.interception_decisions):
            if not intercepted:
                assert Statevector.from_instruction(circuits[idx]).equiv(
                    Statevector.from_instruction(transmitted[idx])
                )

    def test_no_eve_matching_bases_reproduce_alice_bits(self) -> None:
        num_qubits = 100
        alice = Alice(num_qubits=num_qubits, seed=41)
        alice_bits, alice_bases, circuits = alice.prepare_qubits()

        channel = QuantumChannel(interception_rate=0.0)
        transmitted = channel.transmit(circuits)

        bob = Bob(num_qubits=num_qubits, seed=42)
        bob_bits, bob_bases = bob.measure_qubits(transmitted)

        assert len(bob_bits) == num_qubits
        matched_indices = [
            i for i in range(num_qubits) if alice_bases[i] == bob_bases[i]
        ]
        assert len(matched_indices) > 0
        for idx in matched_indices:
            assert bob_bits[idx] == alice_bits[idx]

    def test_channel_with_full_eve_causes_matching_basis_errors(self) -> None:
        num_qubits = 300
        alice = Alice(num_qubits=num_qubits, seed=71)
        alice_bits, alice_bases, circuits = alice.prepare_qubits()

        channel = QuantumChannel(interception_rate=1.0, seed=72)
        transmitted = channel.transmit(circuits)

        bob = Bob(num_qubits=num_qubits, seed=73)
        bob_bits, bob_bases = bob.measure_qubits(transmitted)

        assert channel.transmission_metadata["total_intercepted"] == num_qubits
        matched_indices = [
            i for i in range(num_qubits) if alice_bases[i] == bob_bases[i]
        ]
        errors = sum(1 for i in matched_indices if alice_bits[i] != bob_bits[i])
        qber = errors / len(matched_indices)

        assert errors > 0
        assert 0.15 <= qber <= 0.35
