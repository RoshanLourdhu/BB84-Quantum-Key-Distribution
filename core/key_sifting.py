"""
core/key_sifting.py - Basis Reconciliation and Key Sifting for BB84 QKD.

Responsibilities:
- Compare Alice's encoding bases with Bob's measurement bases.
- Retain bits where bases match and discard positions where bases differ.
- Preserve original qubit indices for full traceability.
"""

from __future__ import annotations

from quantum.circuit_builder import validate_basis, validate_bit


def sift_keys(
    alice_bits: list[int],
    alice_bases: list[str],
    bob_bits: list[int],
    bob_bases: list[str],
) -> dict:
    """
    Perform BB84 basis reconciliation and return sifted keys with index metadata.

    Raises:
        ValueError: If input sequences have mismatched lengths, invalid bits,
            or invalid bases.
    """
    lengths = {len(alice_bits), len(alice_bases), len(bob_bits), len(bob_bases)}
    if len(lengths) != 1:
        raise ValueError(
            "Input sequences must all have the same length; got lengths "
            f"alice_bits={len(alice_bits)}, alice_bases={len(alice_bases)}, "
            f"bob_bits={len(bob_bits)}, bob_bases={len(bob_bases)}."
        )

    matching_positions: list[int] = []
    discarded_positions: list[int] = []
    alice_sifted_key: list[int] = []
    bob_sifted_key: list[int] = []

    for idx, (a_bit, a_basis, b_bit, b_basis) in enumerate(
        zip(alice_bits, alice_bases, bob_bits, bob_bases)
    ):
        validate_bit(a_bit)
        validate_bit(b_bit)
        validate_basis(a_basis)
        validate_basis(b_basis)

        if a_basis == b_basis:
            matching_positions.append(idx)
            alice_sifted_key.append(int(a_bit))
            bob_sifted_key.append(int(b_bit))
        else:
            discarded_positions.append(idx)

    return {
        "matching_positions": matching_positions,
        "discarded_positions": discarded_positions,
        "alice_sifted_key": alice_sifted_key,
        "bob_sifted_key": bob_sifted_key,
        "sifted_key_length": len(matching_positions),
        "discarded_count": len(discarded_positions),
    }
