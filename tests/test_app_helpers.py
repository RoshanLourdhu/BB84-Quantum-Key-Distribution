"""Unit tests for helper functions in app.py."""

from __future__ import annotations

import pandas as pd
import pytest
from matplotlib.figure import Figure
from qiskit import QuantumCircuit

import app


class TestAppHelpers:
    """Tests for testable non-UI helper functions in app.py."""

    def test_parse_optional_seed(self) -> None:
        assert app.parse_optional_seed("") is None
        assert app.parse_optional_seed("   ") is None
        assert app.parse_optional_seed("42") == 42
        with pytest.raises(ValueError):
            app.parse_optional_seed("abc")

    def test_run_live_simulation_zero_eve(self) -> None:
        res = app.run_live_simulation(
            num_qubits=64,
            interception_rate=0.0,
            sample_fraction=0.25,
            qber_threshold=11.0,
            seed=42,
        )
        assert res["protocol"]["total_transmitted_qubits"] == 64
        assert res["protocol"]["total_intercepted"] == 0
        assert res["security"]["qber"] == 0.0
        assert res["security"]["aborted"] is False
        assert len(res["security"]["alice_remaining_key"]) > 0

    def test_run_live_simulation_full_eve(self) -> None:
        res = app.run_live_simulation(
            num_qubits=128,
            interception_rate=1.0,
            sample_fraction=0.25,
            qber_threshold=11.0,
            seed=42,
        )
        assert res["protocol"]["total_intercepted"] == 128
        assert res["security"]["qber"] > 11.0
        assert res["security"]["security_verdict"] == "INSECURE"
        assert res["security"]["aborted"] is True
        assert res["security"]["alice_remaining_key"] == []

    def test_run_live_simulation_insufficient_data(self) -> None:
        res = app.run_live_simulation(
            num_qubits=2,
            interception_rate=0.0,
            sample_fraction=0.25,
            qber_threshold=11.0,
            seed=42,
        )
        assert res["security"]["qber"] is None
        assert res["security"]["security_verdict"] == "INSUFFICIENT_DATA"
        assert res["security"]["aborted"] is True

    def test_build_sifting_table(self) -> None:
        res = app.run_live_simulation(
            num_qubits=30,
            interception_rate=0.5,
            sample_fraction=0.25,
            qber_threshold=11.0,
            seed=7,
        )
        preview = app.build_sifting_table(res["protocol"], res["sifting"], max_rows=10)
        full = app.build_sifting_table(res["protocol"], res["sifting"], max_rows=None)

        assert len(preview) == 10
        assert len(full) == 30
        assert list(full.columns) == [
            "Qubit Index",
            "Alice Bit",
            "Alice Basis",
            "Bob Basis",
            "Bob Bit",
            "Basis Match",
            "Status",
            "Eve Intercepted",
        ]
        assert set(full["Status"]).issubset({"Retained", "Discarded"})

    def test_representative_circuits_and_rendering(self) -> None:
        circuits = app.get_representative_circuits()
        assert len(circuits) == 5
        for title, desc, qc in circuits:
            assert isinstance(title, str) and title
            assert isinstance(desc, str) and desc
            assert isinstance(qc, QuantumCircuit)
            rendered = app.render_circuit_text(qc)
            assert isinstance(rendered, str) and len(rendered) > 0

    def test_export_byte_helpers(self) -> None:
        df = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
        csv_bytes = app.dataframe_to_csv_bytes(df)
        assert b"a,b" in csv_bytes

        fig = Figure(figsize=(4, 3))
        ax = fig.add_subplot(111)
        ax.plot([0, 1], [0, 1])
        png_bytes = app.figure_to_png_bytes(fig)
        assert png_bytes.startswith(b"\x89PNG")
