"""Unit tests for core/key_sifting.py (sift_keys)."""

from __future__ import annotations

import pytest

from core.key_sifting import sift_keys


class TestKeySifting:
    """Tests for BB84 basis reconciliation and key sifting."""

    def test_matching_bases_retained_and_different_discarded(self) -> None:
        alice_bits = [0, 1, 1, 0, 1, 0]
        alice_bases = ["Z", "X", "Z", "X", "Z", "X"]
        bob_bits = [0, 0, 1, 1, 1, 0]
        bob_bases = ["Z", "Z", "Z", "Z", "X", "X"]

        result = sift_keys(alice_bits, alice_bases, bob_bits, bob_bases)

        assert result["matching_positions"] == [0, 2, 5]
        assert result["discarded_positions"] == [1, 3, 4]
        assert result["alice_sifted_key"] == [0, 1, 0]
        assert result["bob_sifted_key"] == [0, 1, 0]
        assert result["sifted_key_length"] == 3
        assert result["discarded_count"] == 3

    def test_original_indices_preserved_for_traceability(self) -> None:
        alice_bits = [1, 0, 1, 1]
        alice_bases = ["X", "Z", "Z", "X"]
        bob_bits = [0, 0, 0, 1]
        bob_bases = ["Z", "Z", "X", "X"]

        result = sift_keys(alice_bits, alice_bases, bob_bits, bob_bases)

        assert result["matching_positions"] == [1, 3]
        assert result["discarded_positions"] == [0, 2]
        assert [alice_bits[i] for i in result["matching_positions"]] == result["alice_sifted_key"]
        assert [bob_bits[i] for i in result["matching_positions"]] == result["bob_sifted_key"]

    def test_empty_input_handled(self) -> None:
        result = sift_keys([], [], [], [])

        assert result["matching_positions"] == []
        assert result["discarded_positions"] == []
        assert result["alice_sifted_key"] == []
        assert result["bob_sifted_key"] == []
        assert result["sifted_key_length"] == 0
        assert result["discarded_count"] == 0

    def test_mismatched_lengths_raise_value_error(self) -> None:
        with pytest.raises(ValueError, match="same length"):
            sift_keys([0, 1], ["Z"], [0, 1], ["Z", "X"])

    def test_invalid_basis_or_bit_raises_value_error(self) -> None:
        with pytest.raises(ValueError):
            sift_keys([0], ["Y"], [0], ["Z"])
        with pytest.raises(ValueError):
            sift_keys([2], ["Z"], [0], ["Z"])
