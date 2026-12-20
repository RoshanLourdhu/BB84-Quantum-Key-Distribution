"""
core/security_analysis.py - QBER Calculation and Eavesdropper Detection.

Responsibilities:
- Randomly sample a fraction (default 25%) of sifted key positions for public
  verification.
- Compute the Quantum Bit Error Rate (QBER) as a percentage.
- Compare QBER against the educational 11% threshold to detect potential
  eavesdropping and either abort key generation or output the remaining
  candidate keys (with disclosed verification bits removed).
"""

from __future__ import annotations

import numpy as np

from quantum.circuit_builder import validate_bit

DEFAULT_SAMPLE_FRACTION = 0.25
EDUCATIONAL_QBER_THRESHOLD = 11.0


def analyze_security(
    alice_sifted: list[int],
    bob_sifted: list[int],
    sample_fraction: float = DEFAULT_SAMPLE_FRACTION,
    qber_threshold: float = EDUCATIONAL_QBER_THRESHOLD,
    seed: int | None = None,
) -> dict:
    """
    Evaluate BB84 sifted keys via random verification sampling and QBER analysis.

    Note:
        The 11% QBER threshold is an educational reference associated with
        idealized BB84 security analysis, not a full production QKD proof.
    """
    if len(alice_sifted) != len(bob_sifted):
        raise ValueError(
            "Alice and Bob sifted keys must have the same length; got "
            f"{len(alice_sifted)} and {len(bob_sifted)}."
        )
    if not (0.0 <= sample_fraction <= 1.0):
        raise ValueError(
            f"sample_fraction must be between 0.0 and 1.0, got {sample_fraction!r}."
        )
    if not (0.0 <= qber_threshold <= 100.0):
        raise ValueError(
            f"qber_threshold must be between 0.0 and 100.0, got {qber_threshold!r}."
        )

    for a_bit, b_bit in zip(alice_sifted, bob_sifted):
        validate_bit(a_bit)
        validate_bit(b_bit)

    sifted_len = len(alice_sifted)
    sample_size = int(sifted_len * sample_fraction)

    if sifted_len == 0 or sample_size == 0:
        return {
            "verification_indices": [],
            "alice_disclosed_bits": [],
            "bob_disclosed_bits": [],
            "num_verification_bits": 0,
            "num_errors": 0,
            "qber": None,
            "security_verdict": "INSUFFICIENT_DATA",
            "intrusion_alert": False,
            "aborted": True,
            "alice_remaining_key": [],
            "bob_remaining_key": [],
        }

    rng = np.random.default_rng(seed)
    chosen = rng.choice(sifted_len, size=sample_size, replace=False)
    verification_indices = sorted(int(idx) for idx in chosen)

    alice_disclosed = [int(alice_sifted[idx]) for idx in verification_indices]
    bob_disclosed = [int(bob_sifted[idx]) for idx in verification_indices]

    num_errors = sum(
        1 for a_bit, b_bit in zip(alice_disclosed, bob_disclosed) if a_bit != b_bit
    )
    qber = (num_errors / sample_size) * 100.0

    if qber > qber_threshold:
        return {
            "verification_indices": verification_indices,
            "alice_disclosed_bits": alice_disclosed,
            "bob_disclosed_bits": bob_disclosed,
            "num_verification_bits": sample_size,
            "num_errors": num_errors,
            "qber": qber,
            "security_verdict": "INSECURE",
            "intrusion_alert": True,
            "aborted": True,
            "alice_remaining_key": [],
            "bob_remaining_key": [],
        }

    disclosed_set = set(verification_indices)
    alice_remaining = [
        int(bit) for idx, bit in enumerate(alice_sifted) if idx not in disclosed_set
    ]
    bob_remaining = [
        int(bit) for idx, bit in enumerate(bob_sifted) if idx not in disclosed_set
    ]

    return {
        "verification_indices": verification_indices,
        "alice_disclosed_bits": alice_disclosed,
        "bob_disclosed_bits": bob_disclosed,
        "num_verification_bits": sample_size,
        "num_errors": num_errors,
        "qber": qber,
        "security_verdict": "SECURE (WITHIN THE SIMULATOR'S EDUCATIONAL THRESHOLD)",
        "intrusion_alert": False,
        "aborted": False,
        "alice_remaining_key": alice_remaining,
        "bob_remaining_key": bob_remaining,
    }
