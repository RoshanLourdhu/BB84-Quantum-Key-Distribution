"""
quantum/alice.py - Alice (Sender) implementation for BB84 QKD.

Responsibilities:
- Generate random classical bits (0 or 1).
- Generate random encoding bases ('Z' or 'X').
- Prepare quantum states using actual Qiskit gates via BB84CircuitBuilder.
"""

from __future__ import annotations

import numpy as np
from qiskit import QuantumCircuit

from quantum.circuit_builder import BB84CircuitBuilder, VALID_BASES


class Alice:
    """Represents the sender (Alice) in the BB84 protocol."""

    def __init__(
        self,
        num_qubits: int,
        seed: int | None = None,
        circuit_builder: BB84CircuitBuilder | None = None,
    ) -> None:
        """Initialize Alice with the number of qubits to prepare."""
        if num_qubits < 1:
            raise ValueError(f"num_qubits must be >= 1, got {num_qubits!r}.")
        self.num_qubits = num_qubits
        self._rng = np.random.default_rng(seed)
        self.circuit_builder = (
            circuit_builder if circuit_builder is not None else BB84CircuitBuilder()
        )
        self.bits: list[int] = []
        self.bases: list[str] = []
        self.circuits: list[QuantumCircuit] = []

    def generate_bits_and_bases(self) -> tuple[list[int], list[str]]:
        """Generate random bits (0/1) and random encoding bases ('Z'/'X')."""
        self.bits = [int(b) for b in self._rng.integers(0, 2, size=self.num_qubits)]
        self.bases = [
            str(b) for b in self._rng.choice(VALID_BASES, size=self.num_qubits)
        ]
        return self.bits, self.bases

    def prepare_states(self) -> list[QuantumCircuit]:
        """Encode Alice's bits and bases into Qiskit QuantumCircuits."""
        if len(self.bits) != self.num_qubits or len(self.bases) != self.num_qubits:
            raise RuntimeError(
                "Bits and bases must be generated before preparing quantum states."
            )
        self.circuits = [
            self.circuit_builder.prepare_state_circuit(bit, basis)
            for bit, basis in zip(self.bits, self.bases)
        ]
        return self.circuits

    def prepare_qubits(self) -> tuple[list[int], list[str], list[QuantumCircuit]]:
        """Generate random bits/bases and return them with prepared circuits."""
        self.generate_bits_and_bases()
        self.prepare_states()
        return self.bits, self.bases, self.circuits
