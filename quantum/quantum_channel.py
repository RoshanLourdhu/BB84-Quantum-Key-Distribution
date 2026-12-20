"""
quantum/quantum_channel.py - Quantum Channel simulation for BB84 QKD.

Responsibilities:
- Coordinate transmission of Alice's prepared quantum circuits to Bob.
- Optionally pass circuits through Eve's intercept-and-resend attack.
- Preserve qubit ordering and count, and record transmission metadata.
"""

from __future__ import annotations

from qiskit import QuantumCircuit

from quantum.circuit_builder import BB84CircuitBuilder
from quantum.eve import Eve


class QuantumChannel:
    """Simulates the quantum transmission channel between Alice and Bob."""

    def __init__(
        self,
        eve: Eve | None = None,
        interception_rate: float = 0.0,
        noise_rate: float = 0.0,
        seed: int | None = None,
        circuit_builder: BB84CircuitBuilder | None = None,
    ) -> None:
        """
        Initialize the quantum channel.

        If `eve` is provided, it is used directly. Otherwise, an `Eve` instance
        is created when `interception_rate > 0.0`.
        """
        if not (0.0 <= interception_rate <= 1.0):
            raise ValueError(
                f"interception_rate must be between 0.0 and 1.0, got {interception_rate!r}."
            )
        if not (0.0 <= noise_rate <= 1.0):
            raise ValueError(
                f"noise_rate must be between 0.0 and 1.0, got {noise_rate!r}."
            )

        self.noise_rate = float(noise_rate)
        if eve is not None:
            self.eve: Eve | None = eve
            self.interception_rate = eve.interception_rate
        elif interception_rate > 0.0:
            self.eve = Eve(
                interception_rate=interception_rate,
                seed=seed,
                circuit_builder=circuit_builder,
            )
            self.interception_rate = float(interception_rate)
        else:
            self.eve = None
            self.interception_rate = 0.0

        self.transmission_metadata: dict = {}

    def transmit(self, circuits: list[QuantumCircuit]) -> list[QuantumCircuit]:
        """
        Transmit Alice's quantum circuits through the channel to Bob.

        Preserves the order and number of qubits and records transmission metadata.
        """
        num_qubits = len(circuits)

        if self.eve is not None:
            transmitted = self.eve.intercept_and_resend(circuits)
            self.transmission_metadata = {
                "num_qubits": num_qubits,
                "eve_present": self.eve.interception_rate > 0.0,
                "interception_rate": self.eve.interception_rate,
                "total_intercepted": self.eve.total_intercepted,
                "intercepted_indices": list(self.eve.intercepted_indices),
                "interception_decisions": list(self.eve.interception_decisions),
            }
        else:
            transmitted = [qc.copy() for qc in circuits]
            self.transmission_metadata = {
                "num_qubits": num_qubits,
                "eve_present": False,
                "interception_rate": 0.0,
                "total_intercepted": 0,
                "intercepted_indices": [],
                "interception_decisions": [False] * num_qubits,
            }

        return transmitted
