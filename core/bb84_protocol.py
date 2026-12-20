"""
core/bb84_protocol.py - End-to-end BB84 Protocol Orchestrator.

Responsibilities:
- Initialize Alice, Eve, QuantumChannel, and Bob.
- Coordinate Alice's state preparation, quantum channel transmission
  (with optional Eve interception), and Bob's quantum measurement.
- Return structured raw simulation outputs without performing key sifting
  or security analysis.
"""

from __future__ import annotations

import numpy as np
from qiskit_aer import AerSimulator

from quantum.alice import Alice
from quantum.bob import Bob
from quantum.circuit_builder import BB84CircuitBuilder
from quantum.eve import Eve
from quantum.quantum_channel import QuantumChannel


class BB84Protocol:
    """Orchestrates a complete run of the BB84 Quantum Key Distribution protocol."""

    def __init__(
        self,
        num_qubits: int = 100,
        interception_rate: float = 0.0,
        seed: int | None = None,
        eve_active: bool | None = None,
    ) -> None:
        """
        Initialize protocol parameters and quantum entities.

        Args:
            num_qubits: Number of qubits Alice prepares and transmits (>= 1).
            interception_rate: Probability in [0.0, 1.0] that Eve intercepts each qubit.
            seed: Optional master random seed for reproducible simulations.
            eve_active: Optional boolean override; if True while interception_rate is 0.0,
                defaults interception_rate to 1.0. If False, forces 0.0.
        """
        if num_qubits < 1:
            raise ValueError(f"num_qubits must be >= 1, got {num_qubits!r}.")
        if not (0.0 <= interception_rate <= 1.0):
            raise ValueError(
                f"interception_rate must be between 0.0 and 1.0, got {interception_rate!r}."
            )

        if eve_active is False:
            effective_rate = 0.0
        elif eve_active is True and interception_rate == 0.0:
            effective_rate = 1.0
        else:
            effective_rate = float(interception_rate)

        self.num_qubits = int(num_qubits)
        self.interception_rate = effective_rate
        self.seed = seed

        if seed is not None:
            children = np.random.SeedSequence(seed).spawn(4)
            alice_seed, eve_seed, bob_seed, sim_seed = (
                int(c.generate_state(1)[0]) for c in children
            )
            simulator = AerSimulator(seed_simulator=sim_seed)
        else:
            alice_seed = eve_seed = bob_seed = None
            simulator = None

        self.circuit_builder = BB84CircuitBuilder(simulator=simulator)
        self.alice = Alice(
            num_qubits=self.num_qubits,
            seed=alice_seed,
            circuit_builder=self.circuit_builder,
        )
        self.eve = Eve(
            interception_rate=self.interception_rate,
            seed=eve_seed,
            circuit_builder=self.circuit_builder,
        )
        self.channel = QuantumChannel(
            eve=self.eve,
            circuit_builder=self.circuit_builder,
        )
        self.bob = Bob(
            num_qubits=self.num_qubits,
            seed=bob_seed,
            circuit_builder=self.circuit_builder,
        )

    def run(self) -> dict:
        """Execute the BB84 quantum transmission and return raw simulation data."""
        alice_bits, alice_bases, prepared_circuits = self.alice.prepare_qubits()
        transmitted_circuits = self.channel.transmit(prepared_circuits)
        bob_bits, bob_bases = self.bob.measure_qubits(transmitted_circuits)

        return {
            "total_transmitted_qubits": self.num_qubits,
            "interception_rate": self.interception_rate,
            "alice_bits": list(alice_bits),
            "alice_bases": list(alice_bases),
            "bob_bases": list(bob_bases),
            "bob_bits": list(bob_bits),
            "eve_interception_decisions": list(self.eve.interception_decisions),
            "eve_intercepted_indices": list(self.eve.intercepted_indices),
            "eve_bases": list(self.eve.bases),
            "eve_outcomes": list(self.eve.intercepted_bits),
            "total_intercepted": self.eve.total_intercepted,
        }
