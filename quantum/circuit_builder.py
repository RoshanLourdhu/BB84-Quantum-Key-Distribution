"""
quantum/circuit_builder.py - Qiskit Quantum Circuit Builder for BB84 QKD.

Responsibilities:
- Construct Qiskit QuantumCircuit instances for Alice's state preparation
  and Bob's measurement in the Z or X basis.
- Transpile and execute circuits on Qiskit AerSimulator.
- Ensure measurement results map cleanly to the target qubits.
"""

from __future__ import annotations

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator

VALID_BASES = ("Z", "X")


def validate_bit(bit: int) -> None:
    """Validate that a classical bit is 0 or 1."""
    if bit not in (0, 1):
        raise ValueError(f"Bit must be 0 or 1, got {bit!r}.")


def validate_basis(basis: str) -> None:
    """Validate that a quantum basis is 'Z' or 'X'."""
    if basis not in VALID_BASES:
        raise ValueError(f"Basis must be one of {VALID_BASES}, got {basis!r}.")


class BB84CircuitBuilder:
    """Builds, transpiles, and simulates Qiskit quantum circuits for BB84."""

    def __init__(self, simulator: AerSimulator | None = None) -> None:
        """Initialize the circuit builder with an AerSimulator backend."""
        self.simulator = simulator if simulator is not None else AerSimulator()

    def prepare_state_circuit(self, bit: int, basis: str) -> QuantumCircuit:
        """
        Construct a 1-qubit, 1-classical-bit circuit encoding `bit` in `basis`.

        Encoding:
        - Z basis, bit 0: |0> (identity)
        - Z basis, bit 1: |1> (X gate)
        - X basis, bit 0: |+> (H gate)
        - X basis, bit 1: |-> (X gate followed by H gate)
        """
        validate_bit(bit)
        validate_basis(basis)

        qc = QuantumCircuit(1, 1)
        if bit == 1:
            qc.x(0)
        if basis == "X":
            qc.h(0)
        return qc

    def measure_circuit(self, circuit: QuantumCircuit, basis: str) -> QuantumCircuit:
        """
        Return a copy of `circuit` with measurement appended in `basis`.

        - Z basis: measure qubit 0 directly into classical bit 0.
        - X basis: apply Hadamard gate on qubit 0, then measure into classical bit 0.
        """
        validate_basis(basis)

        measured = circuit.copy()
        if basis == "X":
            measured.h(0)
        measured.measure(0, 0)
        return measured

    def build_qubit_circuit(
        self, bit: int, alice_basis: str, bob_basis: str
    ) -> QuantumCircuit:
        """Construct a complete single-qubit BB84 prepare-and-measure circuit."""
        prepared = self.prepare_state_circuit(bit, alice_basis)
        return self.measure_circuit(prepared, bob_basis)

    def execute_circuit(
        self, circuit: QuantumCircuit, shots: int = 1
    ) -> dict[str, int]:
        """Transpile and execute a single QuantumCircuit on AerSimulator."""
        if shots < 1:
            raise ValueError(f"shots must be >= 1, got {shots!r}.")
        transpiled = transpile(circuit, self.simulator)
        result = self.simulator.run(transpiled, shots=shots).result()
        return result.get_counts(transpiled)

    def execute_circuits_batch(
        self, circuits: list[QuantumCircuit], shots: int = 1
    ) -> list[dict[str, int]]:
        """Transpile and execute a list of QuantumCircuits on AerSimulator."""
        if shots < 1:
            raise ValueError(f"shots must be >= 1, got {shots!r}.")
        if not circuits:
            return []
        transpiled = transpile(circuits, self.simulator)
        result = self.simulator.run(transpiled, shots=shots).result()
        return [result.get_counts(idx) for idx in range(len(transpiled))]

    def measure_single_shot(self, circuit: QuantumCircuit) -> int:
        """Execute a measured 1-qubit circuit for 1 shot and return 0 or 1."""
        counts = self.execute_circuit(circuit, shots=1)
        bitstring = next(iter(counts))
        return int(bitstring)
