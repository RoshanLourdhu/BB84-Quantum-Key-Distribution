"""
app.py - Streamlit Frontend for the BB84 Quantum Key Distribution
and Eavesdropper Detection Simulator.

This module provides the interactive dashboard UI while delegating all quantum
simulation, key sifting, security analysis, Monte Carlo sweeps, and plotting
to the dedicated backend modules.
"""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st
from matplotlib.figure import Figure
from qiskit import QuantumCircuit

from core.bb84_protocol import BB84Protocol
from core.experiment_runner import (
    DEFAULT_INTERCEPTION_PROBABILITIES,
    ExperimentRunner,
)
from core.key_sifting import sift_keys
from core.security_analysis import analyze_security
from quantum.circuit_builder import BB84CircuitBuilder
from visualization.charts import (
    plot_qber_distribution,
    plot_qber_vs_interception,
    plot_security_verdicts,
    plot_sifted_key_length,
    plot_verification_errors,
)


def parse_optional_seed(seed_text: str) -> int | None:
    """Parse an optional integer seed from text input."""
    cleaned = seed_text.strip()
    if not cleaned:
        return None
    return int(cleaned)


def run_live_simulation(
    num_qubits: int,
    interception_rate: float,
    sample_fraction: float,
    qber_threshold: float,
    seed: int | None = None,
) -> dict:
    """Execute a single BB84 simulation, key sifting, and security analysis."""
    protocol_res = BB84Protocol(
        num_qubits=num_qubits,
        interception_rate=interception_rate,
        seed=seed,
    ).run()

    sifting_res = sift_keys(
        protocol_res["alice_bits"],
        protocol_res["alice_bases"],
        protocol_res["bob_bits"],
        protocol_res["bob_bases"],
    )

    security_res = analyze_security(
        sifting_res["alice_sifted_key"],
        sifting_res["bob_sifted_key"],
        sample_fraction=sample_fraction,
        qber_threshold=qber_threshold,
        seed=seed,
    )

    return {
        "protocol": protocol_res,
        "sifting": sifting_res,
        "security": security_res,
        "config": {
            "num_qubits": num_qubits,
            "interception_rate": interception_rate,
            "sample_fraction": sample_fraction,
            "qber_threshold": qber_threshold,
            "seed": seed,
        },
    }


def build_sifting_table(
    protocol_res: dict, sifting_res: dict, max_rows: int | None = None
) -> pd.DataFrame:
    """Build a structured DataFrame summarizing per-qubit basis sifting."""
    matched_set = set(sifting_res["matching_positions"])
    eve_decisions = protocol_res["eve_interception_decisions"]

    rows = []
    total = protocol_res["total_transmitted_qubits"]
    limit = total if max_rows is None else min(total, max_rows)

    for idx in range(limit):
        is_match = idx in matched_set
        rows.append(
            {
                "Qubit Index": idx,
                "Alice Bit": protocol_res["alice_bits"][idx],
                "Alice Basis": protocol_res["alice_bases"][idx],
                "Bob Basis": protocol_res["bob_bases"][idx],
                "Bob Bit": protocol_res["bob_bits"][idx],
                "Basis Match": is_match,
                "Status": "Retained" if is_match else "Discarded",
                "Eve Intercepted": bool(eve_decisions[idx]),
            }
        )

    return pd.DataFrame(rows)


def get_representative_circuits() -> list[tuple[str, str, QuantumCircuit]]:
    """Generate representative BB84 Qiskit circuits using BB84CircuitBuilder."""
    builder = BB84CircuitBuilder()
    return [
        (
            "Z-Basis Encoding: Bit 0 (|0⟩)",
            "Identity preparation: qubit starts in |0⟩ with no gates applied.",
            builder.prepare_state_circuit(bit=0, basis="Z"),
        ),
        (
            "Z-Basis Encoding: Bit 1 (|1⟩)",
            "Applies an X gate to flip |0⟩ to |1⟩.",
            builder.prepare_state_circuit(bit=1, basis="Z"),
        ),
        (
            "X-Basis Encoding: Bit 0 (|+⟩)",
            "Applies a Hadamard (H) gate to map |0⟩ to |+⟩.",
            builder.prepare_state_circuit(bit=0, basis="X"),
        ),
        (
            "X-Basis Encoding: Bit 1 (|−⟩)",
            "Applies X followed by Hadamard (H) to prepare |−⟩.",
            builder.prepare_state_circuit(bit=1, basis="X"),
        ),
        (
            "Bob's X-Basis Measurement (on |+⟩)",
            "Applies Hadamard (H) before measuring qubit 0 into classical bit 0.",
            builder.measure_circuit(
                builder.prepare_state_circuit(bit=0, basis="X"), basis="X"
            ),
        ),
    ]


def render_circuit_text(circuit: QuantumCircuit) -> str:
    """Render a QuantumCircuit to readable ASCII text with safe fallback."""
    try:
        return str(circuit.draw(output="text"))
    except Exception:
        ops = [inst.operation.name for inst in circuit.data]
        return f"QuantumCircuit(qubits={circuit.num_qubits}, clbits={circuit.num_clbits}, ops={ops})"


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Convert a Pandas DataFrame to UTF-8 CSV bytes."""
    return df.to_csv(index=False).encode("utf-8")


def figure_to_png_bytes(fig: Figure) -> bytes:
    """Render a Matplotlib Figure to PNG bytes in memory."""
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    buf.seek(0)
    return buf.getvalue()


def _render_overview() -> None:
    st.header("Overview")
    st.markdown(
        """
        **Quantum Key Distribution (QKD)** enables two parties (**Alice** and **Bob**)
        to establish a shared secret key over an untrusted quantum channel by encoding
        classical bits into non-orthogonal quantum states.

        ### What is BB84?
        Proposed by Charles Bennett and Gilles Brassard in 1984, **BB84** uses two
        conjugate bases:
        - **Z (Rectilinear) Basis**: encodes `0` as `|0⟩` and `1` as `|1⟩`.
        - **X (Diagonal) Basis**: encodes `0` as `|+⟩` and `1` as `|−⟩`.

        ### Why Two Bases?
        An eavesdropper (**Eve**) cannot measure an unknown quantum state in both bases
        simultaneously without disturbing it. If Eve guesses the wrong basis, her
        intercept-and-resend measurement collapses the state and introduces a **50%**
        error probability when Alice and Bob later happen to share the same basis
        (**25%** expected QBER under 100% interception).

        ### What is QBER?
        The **Quantum Bit Error Rate (QBER)** is the percentage of mismatched bits in
        a randomly disclosed verification sample of the sifted key. A QBER above the
        **11% educational reference threshold** triggers an intrusion alert and aborts
        key generation.

        > **Educational Note:** This simulator demonstrates BB84 principles using Qiskit
        > and Qiskit Aer; it is an educational model and does not implement full
        > production-grade QKD error correction, privacy amplification, or finite-key proofs.
        """
    )
    st.subheader("BB84 Protocol Workflow")
    st.info(
        "Alice (State Preparation) → Quantum Channel (Optional Eve Intercept-Resend) "
        "→ Bob (Quantum Measurement) → Basis Sifting → Security Analysis (QBER Check)"
    )


def _render_live_simulation() -> None:
    st.header("Live BB84 Simulation")
    sim = st.session_state.get("live_sim")
    if sim is None:
        st.info(
            "Configure parameters in the sidebar and click **Run Simulation** to execute "
            "a live Qiskit Aer BB84 simulation."
        )
        return

    proto = sim["protocol"]
    sift = sim["sifting"]
    sec = sim["security"]
    cfg = sim["config"]

    verdict = sec["security_verdict"]
    qber = sec["qber"]
    if sec["intrusion_alert"]:
        st.error(
            f"INTRUSION ALERT: QBER ({qber:.2f}%) exceeded the {cfg['qber_threshold']:.1f}% "
            "threshold. Key generation aborted!"
        )
    elif verdict == "INSUFFICIENT_DATA":
        st.warning(
            "INSUFFICIENT_DATA: Sifted key is too short for a meaningful verification "
            "sample. Key generation aborted safely."
        )
    else:
        st.success(
            f"SECURE: Observed QBER ({qber:.2f}%) is within the {cfg['qber_threshold']:.1f}% "
            "educational threshold."
        )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Transmitted", proto["total_transmitted_qubits"])
    c2.metric("Intercepted by Eve", proto["total_intercepted"])
    c3.metric("Matching Bases", sift["sifted_key_length"])
    c4.metric("Discarded Qubits", sift["discarded_count"])

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Sifted Key Length", sift["sifted_key_length"])
    c6.metric("Verification Sample", sec["num_verification_bits"])
    c7.metric("Verification Errors", sec["num_errors"])
    c8.metric("QBER", f"{qber:.2f}%" if qber is not None else "N/A")

    c9, c10, c11 = st.columns(3)
    c9.metric("Security Verdict", verdict)
    c10.metric("Key Generation Aborted", "Yes" if sec["aborted"] else "No")
    c11.metric(
        "Remaining Candidate Key",
        len(sec["alice_remaining_key"]) if not sec["aborted"] else 0,
    )


def _render_circuit_explorer() -> None:
    st.header("Quantum Circuit Explorer")
    st.write(
        "Representative 1-qubit circuits constructed directly via `BB84CircuitBuilder`:"
    )
    for title, desc, qc in get_representative_circuits():
        with st.expander(title, expanded=True):
            st.caption(desc)
            st.code(render_circuit_text(qc), language="text")


def _render_key_sifting() -> None:
    st.header("Key Sifting")
    sim = st.session_state.get("live_sim")
    if sim is None:
        st.info("Run a simulation from the sidebar to inspect basis sifting.")
        return

    proto = sim["protocol"]
    sift = sim["sifting"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Qubits", proto["total_transmitted_qubits"])
    c2.metric("Matching Positions", sift["sifted_key_length"])
    c3.metric("Discarded Positions", sift["discarded_count"])

    st.subheader("Basis Reconciliation Preview (First 25 Qubits)")
    preview_df = build_sifting_table(proto, sift, max_rows=25)
    st.dataframe(preview_df, use_container_width=True, hide_index=True)

    with st.expander("View Full Sifting Table & Sifted Bit Sequences"):
        full_df = build_sifting_table(proto, sift, max_rows=None)
        st.dataframe(full_df, use_container_width=True, hide_index=True)
        st.write("**Matching Original Indices:**", sift["matching_positions"])
        st.write("**Discarded Original Indices:**", sift["discarded_positions"])
        st.write("**Alice Sifted Key:**", "".join(map(str, sift["alice_sifted_key"])))
        st.write("**Bob Sifted Key:**", "".join(map(str, sift["bob_sifted_key"])))


def _render_security_analysis() -> None:
    st.header("Security Analysis")
    sim = st.session_state.get("live_sim")
    if sim is None:
        st.info("Run a simulation from the sidebar to inspect security analysis.")
        return

    sec = sim["security"]
    cfg = sim["config"]
    qber = sec["qber"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Observed QBER", f"{qber:.2f}%" if qber is not None else "INSUFFICIENT_DATA")
    c2.metric("Educational Threshold", f"{cfg['qber_threshold']:.1f}%")
    c3.metric("Eavesdropper Alert", "DETECTED" if sec["intrusion_alert"] else "None")

    c4, c5, c6 = st.columns(3)
    c4.metric("Verification Sample Size", sec["num_verification_bits"])
    c5.metric("Verification Errors", sec["num_errors"])
    c6.metric("Security Verdict", sec["security_verdict"])

    st.markdown(
        """
        ### QBER Calculation & Verification Sampling
        - A random subset of the sifted key (configured verification sample fraction) is
          publicly disclosed and compared between Alice and Bob.
        - **Formula:** `QBER = (Verification Errors / Disclosed Verification Bits) × 100`
        - **Key Hygiene:** All disclosed verification bits are permanently removed from
          both Alice's and Bob's remaining candidate keys.
        """
    )

    if sec["security_verdict"] == "INSUFFICIENT_DATA":
        st.warning(
            "Verification sample size is 0 (sifted key too short). Status is "
            "`INSUFFICIENT_DATA` and key generation is aborted rather than reporting 0% QBER."
        )
    elif sec["aborted"]:
        st.error(
            "QBER exceeds the threshold. Key generation was aborted and no candidate "
            "secret key is exposed."
        )
    else:
        st.success(
            f"Candidate key generated with {len(sec['alice_remaining_key'])} bits "
            "(disclosed verification bits excluded)."
        )
        with st.expander("View Remaining Candidate Keys"):
            st.code("".join(map(str, sec["alice_remaining_key"])), language="text")


def _render_monte_carlo() -> None:
    st.header("Monte Carlo Experiments")
    col1, col2, col3 = st.columns(3)
    mc_qubits = col1.slider("Qubits per Trial", 16, 512, 256, step=16)
    mc_trials = col2.slider("Trials per Probability", 2, 50, 20, step=1)
    mc_seed_text = col3.text_input("Experiment Seed (optional)", value="42")

    mc_probs = st.multiselect(
        "Eve Interception Probabilities",
        options=[0.0, 0.1, 0.25, 0.50, 0.75, 0.9, 1.0],
        default=DEFAULT_INTERCEPTION_PROBABILITIES,
    )

    if st.button("Run Experiment", type="primary"):
        if not mc_probs:
            st.error("Select at least one interception probability.")
        else:
            try:
                mc_seed = parse_optional_seed(mc_seed_text)
            except ValueError:
                st.error("Experiment seed must be an integer or blank.")
                return

            with st.spinner("Running Monte Carlo Qiskit Aer simulations..."):
                runner = ExperimentRunner(
                    num_qubits=mc_qubits,
                    interception_probabilities=sorted(mc_probs),
                    trials_per_probability=mc_trials,
                    seed=mc_seed,
                )
                mc_res = runner.run_sweep(export=True)
                detailed_df = mc_res["detailed_df"]
                summary_df = mc_res["summary_df"]

                figs = {
                    "qber_vs_interception.png": plot_qber_vs_interception(summary_df),
                    "qber_distribution.png": plot_qber_distribution(detailed_df),
                    "security_verdict_distribution.png": plot_security_verdicts(detailed_df),
                    "sifted_key_length.png": plot_sifted_key_length(summary_df),
                    "verification_errors.png": plot_verification_errors(detailed_df),
                }
                st.session_state["mc_result"] = mc_res
                st.session_state["mc_figs"] = figs
                st.session_state["mc_pngs"] = {
                    name: figure_to_png_bytes(fig) for name, fig in figs.items()
                }
            st.success(
                f"Completed {mc_res['total_simulations']} simulations and exported CSVs."
            )

    mc_res = st.session_state.get("mc_result")
    if mc_res is None:
        st.info("Click **Run Experiment** to execute a Monte Carlo sweep.")
        return

    summary_df = mc_res["summary_df"]
    detailed_df = mc_res["detailed_df"]

    st.subheader("Aggregated Summary Statistics")
    st.dataframe(summary_df.round(4), use_container_width=True, hide_index=True)

    figs = st.session_state.get("mc_figs", {})
    if figs:
        st.subheader("Experiment Visualizations")
        t1, t2, t3, t4, t5 = st.tabs(
            [
                "QBER vs Interception",
                "QBER Distribution",
                "Security Verdicts",
                "Sifted Key Length",
                "Verification Errors",
            ]
        )
        with t1:
            st.pyplot(figs["qber_vs_interception.png"])
        with t2:
            st.pyplot(figs["qber_distribution.png"])
        with t3:
            st.pyplot(figs["security_verdict_distribution.png"])
        with t4:
            st.pyplot(figs["sifted_key_length.png"])
        with t5:
            st.pyplot(figs["verification_errors.png"])

    with st.expander("View Detailed Trial-Level Results"):
        st.dataframe(detailed_df, use_container_width=True, hide_index=True)


def _render_reports_and_downloads() -> None:
    st.header("Reports & Downloads")
    mc_res = st.session_state.get("mc_result")
    if mc_res is None:
        st.info(
            "Run a Monte Carlo experiment in the **Monte Carlo Experiments** section "
            "to generate downloadable CSV reports and PNG charts."
        )
        return

    detailed_df = mc_res["detailed_df"]
    summary_df = mc_res["summary_df"]
    pngs = st.session_state.get("mc_pngs", {})

    col1, col2 = st.columns(2)
    col1.download_button(
        label="Download Detailed Experiment CSV",
        data=dataframe_to_csv_bytes(detailed_df),
        file_name="bb84_experiment_results.csv",
        mime="text/csv",
    )
    col2.download_button(
        label="Download Summary Results CSV",
        data=dataframe_to_csv_bytes(summary_df),
        file_name="bb84_summary_results.csv",
        mime="text/csv",
    )

    if pngs:
        st.subheader("Download Experiment Charts (PNG)")
        cols = st.columns(len(pngs))
        for col, (filename, png_bytes) in zip(cols, pngs.items()):
            col.download_button(
                label=filename.replace(".png", "").replace("_", " ").title(),
                data=png_bytes,
                file_name=filename,
                mime="image/png",
            )


def main() -> None:
    """Entry point for the BB84 QKD & Eavesdropper Detection Streamlit app."""
    st.set_page_config(
        page_title="BB84 QKD & Eavesdropper Detection Simulator",
        layout="wide",
    )
    st.title("BB84 Quantum Key Distribution & Eavesdropper Detection Simulator")
    st.caption(
        "Interactive Qiskit & Qiskit Aer simulator demonstrating BB84 key distribution, "
        "intercept-and-resend eavesdropping, and QBER-based intrusion detection."
    )

    st.sidebar.title("Navigation & Controls")
    section = st.sidebar.radio(
        "Select Section",
        [
            "Overview",
            "Live Simulation",
            "Quantum Circuit Explorer",
            "Key Sifting",
            "Security Analysis",
            "Monte Carlo Experiments",
            "Reports & Downloads",
        ],
    )

    st.sidebar.divider()
    st.sidebar.subheader("Simulation Parameters")
    num_qubits = st.sidebar.slider("Number of Qubits", 2, 512, 128, step=1)
    interception_pct = st.sidebar.slider(
        "Eve Interception Probability (%)", 0, 100, 0, step=5
    )
    seed_text = st.sidebar.text_input("Random Seed (optional)", value="42")
    qber_threshold = st.sidebar.slider(
        "Educational QBER Threshold (%)", 1.0, 50.0, 11.0, step=0.5
    )
    sample_pct = st.sidebar.slider(
        "Verification Sample Fraction (%)", 5, 50, 25, step=5
    )

    if st.sidebar.button("Run Simulation", type="primary", use_container_width=True):
        try:
            seed = parse_optional_seed(seed_text)
        except ValueError:
            st.sidebar.error("Random seed must be an integer or blank.")
        else:
            with st.spinner("Executing BB84 Qiskit Aer simulation..."):
                st.session_state["live_sim"] = run_live_simulation(
                    num_qubits=num_qubits,
                    interception_rate=interception_pct / 100.0,
                    sample_fraction=sample_pct / 100.0,
                    qber_threshold=qber_threshold,
                    seed=seed,
                )

    section_handlers = {
        "Overview": _render_overview,
        "Live Simulation": _render_live_simulation,
        "Quantum Circuit Explorer": _render_circuit_explorer,
        "Key Sifting": _render_key_sifting,
        "Security Analysis": _render_security_analysis,
        "Monte Carlo Experiments": _render_monte_carlo,
        "Reports & Downloads": _render_reports_and_downloads,
    }
    section_handlers[section]()


if __name__ == "__main__":
    main()
