"""
quantum/bob.py - Bob (Receiver) implementation for BB84 QKD.

Responsibilities:
- Generate random measurement bases ('Z' or 'X') independently of Alice.
- Measure incoming quantum circuits using Qiskit AerSimulator.
- Return Bob's classical measurement outcomes and measurement bases.
"""

from __future__ import annotations

import numpy as np
from qiskit import QuantumCircuit

from quantum.circuit_builder import BB84CircuitBuilder, VALID_BASES, validate_basis


class Bob:
    """Represents the receiver (Bob) in the BB84 protocol."""

    def __init__(
        self,
        num_qubits: int,
        seed: int | None = None,
        circuit_builder: BB84CircuitBuilder | None = None,
    ) -> None:
        """Initialize Bob with the expected number of qubits."""
        if num_qubits < 1:
            raise ValueError(f"num_qubits must be >= 1, got {num_qubits!r}.")
        self.num_qubits = num_qubits
        self._rng = np.random.default_rng(seed)
        self.circuit_builder = (
            circuit_builder if circuit_builder is not None else BB84CircuitBuilder()
        )
        self.bases: list[str] = []
        self.measured_bits: list[int] = []
        self.measured_circuits: list[QuantumCircuit] = []

    def generate_measurement_bases(self) -> list[str]:
        """Generate random measurement bases ('Z'/'X') independently of Alice."""
        self.bases = [
            str(b) for b in self._rng.choice(VALID_BASES, size=self.num_qubits)
        ]
        return self.bases

    def measure_qubits(
        self,
        circuits: list[QuantumCircuit],
        bases: list[str] | None = None,
    ) -> tuple[list[int], list[str]]:
        """
        Measure incoming quantum circuits in Bob's bases using AerSimulator.

        - Z basis: measure directly.
        - X basis: apply Hadamard gate before measurement.
        """
        if len(circuits) != self.num_qubits:
            raise ValueError(
                f"Expected {self.num_qubits} circuits, got {len(circuits)}."
            )

        if bases is not None:
            if len(bases) != self.num_qubits:
                raise ValueError(
                    f"Expected {self.num_qubits} bases, got {len(bases)}."
                )
            for basis in bases:
                validate_basis(basis)
            self.bases = list(bases)
        elif len(self.bases) != self.num_qubits:
            self.generate_measurement_bases()

        self.measured_circuits = [
            self.circuit_builder.measure_circuit(qc, basis)
            for qc, basis in zip(circuits, self.bases)
        ]

        counts_list = self.circuit_builder.execute_circuits_batch(
            self.measured_circuits, shots=1
        )
        self.measured_bits = [int(next(iter(counts))) for counts in counts_list]
        return self.measured_bits, self.bases
