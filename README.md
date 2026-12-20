# BB84 Quantum Key Distribution & Eavesdropper Detection Simulator

An educational, modular **Quantum Computing** simulator implementing the **BB84 Quantum Key Distribution (QKD)** protocol with **Python**, **Qiskit**, **Qiskit Aer**, and an interactive **Streamlit** dashboard.

---

## 1. Project Overview

**BB84 Quantum Key Distribution & Eavesdropper Detection Simulator** demonstrates how quantum mechanics enables two parties (**Alice** and **Bob**) to establish a shared secret key while detecting an active intercept-and-resend eavesdropper (**Eve**) via the **Quantum Bit Error Rate (QBER)**. Unlike classical toy demonstrations that compare bit arrays, every qubit in this simulator is prepared, transmitted, optionally intercepted, and measured using actual **Qiskit `QuantumCircuit`** objects executed on **`AerSimulator`**.

---

## 2. Problem Statement

Classical public-key cryptography relies on computational hardness assumptions (such as integer factorization or discrete logarithms) that are vulnerable to future large-scale quantum computers running Shor's algorithm. Quantum Key Distribution addresses key exchange security using physical laws of quantum mechanics, where eavesdropping on unknown non-orthogonal quantum states inevitably introduces measurable disturbances.

---

## 3. Project Objectives

- Implement the end-to-end **BB84 QKD protocol** using real Qiskit quantum circuits and Qiskit Aer simulation.
- Model an active **intercept-and-resend eavesdropper (Eve)** with configurable interception probabilities from `0%` to `100%`.
- Implement **basis reconciliation (key sifting)**, **verification sampling**, and **QBER-based intrusion detection**.
- Conduct **Monte Carlo experiments** across interception probabilities and export reproducible CSV datasets and Matplotlib visualizations.
- Provide an interactive **Streamlit** dashboard for live simulations, circuit inspection, and statistical analysis.

---

## 4. Key Features

- **Real Quantum Circuit Simulation**: Qubit preparation (`|0⟩`, `|1⟩`, `|+⟩`, `|−⟩`) and basis measurements (`Z`, `X`) executed on Qiskit `AerSimulator`.
- **Two-Stage Intercept-and-Resend Eavesdropping**: Eve measures intercepted qubits on `AerSimulator` in random bases and prepares replacement quantum states for Bob.
- **Automated Key Sifting & Traceability**: Retains matching-basis positions and tracks original qubit indices.
- **QBER Security Analysis**: Discloses a `25%` verification sample (removed from candidate keys), computes QBER, and aborts key generation if QBER exceeds the `11%` educational threshold.
- **Monte Carlo `ExperimentRunner`**: Executes multi-trial sweeps, computes aggregated statistics (mean, std, min, max QBER, insecure/aborted rates), and exports CSVs.
- **Five Publication-Ready Visualizations**: Automated Matplotlib charts for QBER trends, distributions, security verdicts, sifted key lengths, and verification errors.
- **Interactive Streamlit Dashboard**: Seven-section UI with session-state caching, circuit explorer, and CSV/PNG downloads.

---

## 5. BB84 Protocol Explanation

1. **Alice's Random Bit & Basis Generation**: `Alice` generates `N` random classical bits (`0`/`1`) and `N` random encoding bases (`Z` or `X`).
2. **Qiskit Quantum State Encoding**:
   - `Z` basis, bit `0` → `|0⟩` (identity)
   - `Z` basis, bit `1` → `|1⟩` (`X` gate)
   - `X` basis, bit `0` → `|+⟩` (`H` gate)
   - `X` basis, bit `1` → `|−⟩` (`X` gate followed by `H` gate)
3. **Quantum Channel & Eve's Intercept-and-Resend Attack**: `QuantumChannel` transmits Alice's circuits to Bob. With configured `interception_rate`, `Eve` independently decides whether to intercept each qubit. For intercepted qubits, Eve measures in a random `Z`/`X` basis on `AerSimulator` (Stage A) and prepares a replacement circuit encoding her outcome in her basis (Stage B). Non-intercepted qubits pass unchanged.
4. **Bob's Random Basis Measurement**: `Bob` independently generates random `Z`/`X` measurement bases. For `Z`, he measures directly; for `X`, he applies an `H` gate before `measure(0, 0)` on `AerSimulator`.
5. **Basis Sifting**: `sift_keys()` compares Alice's and Bob's bases publicly, retaining bits where bases match and discarding mismatched positions.
6. **Verification Sampling & QBER**: `analyze_security()` randomly discloses `25%` of the sifted key positions, computes `QBER = (errors / verification_bits) × 100`, and removes disclosed bits from both candidate keys.
7. **Security Threshold & Abort Decision**: If `QBER > 11.0%`, an intrusion alert is raised (`INSECURE`) and key generation is aborted (`[]` returned). If the sifted key is too short to form a verification sample (`0` verification bits), it returns `INSUFFICIENT_DATA` and aborts safely.
8. **Monte Carlo Experimentation**: `ExperimentRunner` repeats the full pipeline across multiple trials and interception probabilities using independent `SeedSequence` child seeds.

---

## 6. Quantum Concepts Used

- **Superposition**: Hadamard (`H`) gates map computational basis states `|0⟩`/`|1⟩` into diagonal superposition states `|+⟩`/`|−⟩`.
- **Non-Orthogonal State Indistinguishability & No-Cloning**: Eve cannot clone or simultaneously measure a qubit in both `Z` and `X` bases without disturbing it.
- **Measurement Collapse**: Measuring a `Z`-encoded state in the `X` basis (or vice versa) collapses it to a uniform random outcome (`50%` error probability when re-measured in the original basis).
- **Quantum Bit Error Rate (QBER)**: Quantifies channel disturbance introduced by eavesdropping.

---

## 7. System Architecture

```text
+-------------------+       +------------------------+       +-------------------+
|   quantum/alice   | ----> | quantum/quantum_channel| ----> |    quantum/bob    |
|  (State Prep QC)  |       |  (Optional quantum/eve)|       |  (Measurement QC) |
+-------------------+       +------------------------+       +-------------------+
                                                                       |
                                                                       v
+-------------------+       +------------------------+       +-------------------+
|   app.py (UI)     | <---- | core/security_analysis | <---- |  core/key_sifting |
|  & visualization/ |       | (25% Sample, 11% QBER) |       | (Basis Matching)  |
+-------------------+       +------------------------+       +-------------------+
```

---

## 8. Project Workflow

`Alice (Prepare Qubits)` → `Quantum Channel (Optional Eve Intercept-Resend)` → `Bob (Measure Qubits)` → `Basis Sifting` → `Security Analysis (QBER Check)` → `Candidate Key or Abort`

---

## 9. Technology Stack

- **Language**: Python `3.11.9`
- **Quantum Framework**: Qiskit `1.4.6`, Qiskit Aer `0.16.4`
- **Frontend**: Streamlit `1.68.0`
- **Data & Numerics**: NumPy, Pandas
- **Visualization**: Matplotlib
- **Testing**: pytest

---

## 10. Project Directory Structure

```text
BB84-Quantum-Key-Distribution/
│
├── app.py                              # Interactive Streamlit dashboard
├── requirements.txt                    # Tested Python dependencies
├── README.md                           # Project documentation
├── .gitignore                          # Git ignore rules
│
├── quantum/
│   ├── __init__.py
│   ├── alice.py                        # Alice state preparation
│   ├── bob.py                          # Bob quantum measurement
│   ├── eve.py                          # Eve two-stage intercept-and-resend
│   ├── quantum_channel.py              # Quantum channel coordinator
│   └── circuit_builder.py              # Qiskit circuit builder & Aer runner
│
├── core/
│   ├── __init__.py
│   ├── bb84_protocol.py                # End-to-end BB84 orchestrator
│   ├── key_sifting.py                  # Basis reconciliation & key sifting
│   ├── security_analysis.py            # Verification sampling & QBER check
│   └── experiment_runner.py            # Monte Carlo parameter sweep runner
│
├── visualization/
│   ├── __init__.py
│   └── charts.py                       # Five Matplotlib analysis charts
│
├── tests/
│   ├── __init__.py
│   ├── test_alice_bob.py
│   ├── test_app_helpers.py
│   ├── test_bb84_protocol.py
│   ├── test_eavesdropper.py
│   ├── test_experiment_runner.py
│   ├── test_key_sifting.py
│   ├── test_quantum_channel.py
│   ├── test_security_analysis.py
│   ├── test_validation_edge_cases.py
│   └── test_visualizations.py
│
├── outputs/
│   ├── bb84_experiment_results.csv
│   ├── bb84_summary_results.csv
│   └── charts/
│       ├── qber_vs_interception.png
│       ├── qber_distribution.png
│       ├── security_verdict_distribution.png
│       ├── sifted_key_length.png
│       └── verification_errors.png
│
└── screenshots/
```

---

## 11. Installation & Virtual Environment Setup

1. Clone the repository:
   ```powershell
   git clone https://github.com/RoshanLourdhu/BB84-Quantum-Key-Distribution.git
   cd BB84-Quantum-Key-Distribution
   ```
2. Create and activate a Python `3.11` virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install the tested dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

---

## 12. Launching the Streamlit Application

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

---

## 13. Running Automated Tests

Run the full `pytest` suite (`68` tests across all modules):
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 14. Executing Monte Carlo Experiments

Run the default `ExperimentRunner` sweep (`256` qubits × `5` probabilities × `20` trials = `100` simulations) and regenerate CSVs:
```powershell
.\.venv\Scripts\python.exe -c "from core.experiment_runner import ExperimentRunner; ExperimentRunner(seed=42).run_sweep(export=True)"
```

---

## 15. Experimental Configuration & Actual Results

### Default Exported Experiment (`outputs/bb84_experiment_results.csv`, `outputs/bb84_summary_results.csv`)
- **Qubits per trial**: `256`
- **Interception probabilities**: `[0.0, 0.25, 0.50, 0.75, 1.0]`
- **Trials per probability**: `20` (`100` total simulations)
- **Verification sample fraction**: `0.25` (`25%`)
- **Educational QBER threshold**: `11.0%`

### High-Sample Statistical Validation (Stage 9)
- **Configuration**: `1,024` qubits per trial, `30` trials per interception probability, `5` probabilities (`150` total simulations), `seed=2026`.

| Eve Interception | Theoretical QBER | Observed Mean QBER |
| :---: | :---: | :---: |
| `0%` | `0%` | `0%` |
| `25%` | `6.25%` | `6.3572%` |
| `50%` | `12.50%` | `12.5031%` |
| `75%` | `18.75%` | `18.2351%` |
| `100%` | `25%` | `25.7111%` |

### QBER vs. Eve Interception Analysis
Under an ideal intercept-and-resend attack with random `Z`/`X` choices, Eve chooses the wrong basis `50%` of the time. When Alice and Bob share the same basis, Eve's wrong-basis measurement causes a `50%` bit-flip probability at Bob's detector:

$$\text{Expected QBER} \approx 0.5 \times 0.5 \times p_{\text{intercept}} = 25\% \times p_{\text{intercept}}$$

Theoretical values represent asymptotic expectations, whereas observed simulated measurements exhibit small finite-sample variance due to random basis selection, quantum measurement collapse, and `25%` verification sampling.

---

## 16. Visualization Examples

### Mean QBER vs. Eve Interception Probability
![Mean QBER vs Eve Interception Probability](outputs/charts/qber_vs_interception.png)
*Mean QBER with ±1 standard deviation error bars across interception probabilities, compared against the 11% educational QBER threshold.*

### Trial-Level QBER Distribution
![Trial-Level QBER Distribution](outputs/charts/qber_distribution.png)
*Box plots showing trial-to-trial QBER spread and outliers across all five interception probabilities.*

### Security Verdict Distribution
![Security Verdict Distribution](outputs/charts/security_verdict_distribution.png)
*Percentage of trials classified as `SECURE` vs. `INSECURE` at each interception level.*

### Average Sifted Key Length
![Average Sifted Key Length](outputs/charts/sifted_key_length.png)
*Mean sifted key length (~50% of transmitted qubits) across interception probabilities.*

### Verification Errors
![Verification Errors](outputs/charts/verification_errors.png)
*Distribution and mean trend of verification sample bit mismatches across interception probabilities.*

---

## 17. Security Analysis

- **Verification Sample Removal**: Disclosed verification bits are permanently removed from both Alice's and Bob's candidate keys.
- **Educational Threshold (`11%`)**: Trials with `QBER > 11.0%` are flagged `INSECURE`, raise an intrusion alert, abort key generation, and return empty remaining keys (`[]`).
- **Insufficient Data Handling**: Short sifted keys yielding `0` verification bits are classified `INSUFFICIENT_DATA` and aborted rather than reporting `0%` QBER.

---

## 18. Limitations

- **Educational Scope**: This simulator does not implement classical error correction (information reconciliation), privacy amplification, authenticated classical channels, or finite-key security proofs.
- **Idealized Noiseless Channel**: Channel noise models (`QuantumChannel.noise_rate`) are not yet coupled to Qiskit Aer noise models, so observed errors stem solely from Eve's intercept-and-resend attack.
- **Single-Attack Model**: Only intercept-and-resend eavesdropping is modeled (not photon-number splitting or collective/coherent attacks).

---

## 19. Future Enhancements

- Integrate Qiskit Aer depolarizing and bit-flip noise models into `QuantumChannel`.
- Add classical Cascade/LDPC error correction and Toeplitz-matrix privacy amplification.
- Support decoy-state BB84 or E91 entanglement-based QKD protocols.

---

## 20. References

1. C. H. Bennett and G. Brassard, *"Quantum cryptography: Public key distribution and coin tossing,"* Proceedings of IEEE International Conference on Computers, Systems and Signal Processing, Bangalore, India, pp. 175–179, 1984.
2. P. W. Shor and J. Preskill, *"Simple proof of security of the BB84 quantum key distribution protocol,"* Physical Review Letters, vol. 85, no. 2, pp. 441–444, 2000.
3. Qiskit Documentation: [https://docs.quantum.ibm.com/](https://docs.quantum.ibm.com/)
4. Qiskit Aer Documentation: [https://qiskit.github.io/qiskit-aer/](https://qiskit.github.io/qiskit-aer/)

---

## 21. AI Assistance Disclosure

Portions of the code scaffolding, test suite organization, and documentation structure were developed with AI-assisted software engineering support, with all quantum circuit behavior, statistical validation experiments, and automated tests executed and verified locally on Python `3.11.9`, Qiskit `1.4.6`, and Qiskit Aer `0.16.4`.
