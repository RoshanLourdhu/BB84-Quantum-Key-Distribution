"""
quantum/eve.py - Eve (Eavesdropper) implementation for BB84 QKD.

Responsibilities:
- Simulate two-stage intercept-and-resend eavesdropping on qubits in transit:
  Stage A: Measure intercepted Alice-prepared circuits on AerSimulator using
           randomly selected bases ('Z' or 'X').
  Stage B: Prepare replacement quantum circuits encoding Eve's measurement
           outcomes in Eve's selected bases, while passing non-intercepted
           circuits through unchanged.
- Record interception decisions, indices, bases, outcomes, and replacements.
"""

from __future__ import annotations

import numpy as np
from qiskit import QuantumCircuit

from quantum.circuit_builder import BB84CircuitBuilder, VALID_BASES


class Eve:
    """Represents an eavesdropper (Eve) performing intercept-and-resend attacks."""

    def __init__(
        self,
        interception_rate: float = 0.0,
        seed: int | None = None,
        circuit_builder: BB84CircuitBuilder | None = None,
    ) -> None:
        """Initialize Eve with an interception probability in [0.0, 1.0]."""
        if not (0.0 <= interception_rate <= 1.0):
            raise ValueError(
                f"interception_rate must be between 0.0 and 1.0, got {interception_rate!r}."
            )
        self.interception_rate = float(interception_rate)
        self._rng = np.random.default_rng(seed)
        self.circuit_builder = (
            circuit_builder if circuit_builder is not None else BB84CircuitBuilder()
        )

        self.interception_decisions: list[bool] = []
        self.intercepted_indices: list[int] = []
        self.bases: list[str | None] = []
        self.intercepted_bits: list[int | None] = []
        self.replacement_circuits: list[QuantumCircuit | None] = []
        self.total_intercepted: int = 0

    def intercept_and_resend(
        self, circuits: list[QuantumCircuit]
    ) -> list[QuantumCircuit]:
        """
        Perform two-stage intercept-and-resend on incoming quantum circuits.

        Preserves the original qubit count and ordering.
        """
        num_qubits = len(circuits)
        self.interception_decisions = [
            bool(self._rng.random() < self.interception_rate)
            for _ in range(num_qubits)
        ]
        self.intercepted_indices = [
            idx for idx, intercepted in enumerate(self.interception_decisions) if intercepted
        ]
        self.total_intercepted = len(self.intercepted_indices)

        self.bases = [None] * num_qubits
        self.intercepted_bits = [None] * num_qubits
        self.replacement_circuits = [None] * num_qubits

        if num_qubits == 0:
            return []

        # Stage A: Measure intercepted circuits on AerSimulator.
        if self.intercepted_indices:
            chosen_bases = [
                str(b)
                for b in self._rng.choice(VALID_BASES, size=self.total_intercepted)
            ]
            measured_circuits = []
            for idx, basis in zip(self.intercepted_indices, chosen_bases):
                self.bases[idx] = basis
                measured_circuits.append(
                    self.circuit_builder.measure_circuit(circuits[idx], basis)
                )

            counts_list = self.circuit_builder.execute_circuits_batch(
                measured_circuits, shots=1
            )
            for idx, counts in zip(self.intercepted_indices, counts_list):
                self.intercepted_bits[idx] = int(next(iter(counts)))

        # Stage B: Prepare replacement states for intercepted qubits; pass others unchanged.
        output_circuits: list[QuantumCircuit] = []
        for idx in range(num_qubits):
            if self.interception_decisions[idx]:
                measured_bit = self.intercepted_bits[idx]
                basis = self.bases[idx]
                assert measured_bit is not None and basis is not None
                replacement = self.circuit_builder.prepare_state_circuit(
                    measured_bit, basis
                )
                self.replacement_circuits[idx] = replacement
                output_circuits.append(replacement)
            else:
                output_circuits.append(circuits[idx].copy())

        return output_circuits
