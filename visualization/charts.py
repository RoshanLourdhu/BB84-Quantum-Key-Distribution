"""
visualization/charts.py - Reusable Matplotlib Visualization Helpers for BB84 QKD.

Responsibilities:
- Generate publication-ready Matplotlib Figure objects from ExperimentRunner
  DataFrames without any Streamlit dependency.
- Validate required DataFrame columns and handle empty or NaN-containing
  inputs gracefully.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.figure import Figure


def _validate_columns(
    df: pd.DataFrame, required: set[str], func_name: str
) -> None:
    """Validate that `df` contains all required columns."""
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(
            f"{func_name} requires columns {sorted(required)}, "
            f"missing: {missing}."
        )


def _empty_figure(title: str, message: str = "No valid data available.") -> Figure:
    """Return a clean placeholder Figure when no valid data is present."""
    fig = Figure(figsize=(8, 5), dpi=120)
    ax = fig.add_subplot(111)
    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.text(
        0.5,
        0.5,
        message,
        ha="center",
        va="center",
        fontsize=11,
        color="#555555",
        transform=ax.transAxes,
    )
    ax.set_xticks([])
    ax.set_yticks([])
    fig.tight_layout()
    return fig


def plot_qber_vs_interception(
    summary_df: pd.DataFrame, qber_threshold: float = 11.0
) -> Figure:
    """Plot Mean QBER (%) with std-dev error bars vs Eve interception probability."""
    _validate_columns(
        summary_df,
        {"interception_probability", "mean_qber", "std_qber"},
        "plot_qber_vs_interception",
    )
    title = "Mean QBER vs. Eve Interception Probability"
    valid = summary_df.dropna(subset=["mean_qber"]).sort_values(
        "interception_probability"
    )
    if valid.empty:
        return _empty_figure(title, "No valid QBER measurements to plot.")

    x_pct = valid["interception_probability"].astype(float) * 100.0
    y_mean = valid["mean_qber"].astype(float)
    y_std = valid["std_qber"].fillna(0.0).astype(float)

    fig = Figure(figsize=(8, 5), dpi=120)
    ax = fig.add_subplot(111)
    ax.errorbar(
        x_pct,
        y_mean,
        yerr=y_std,
        fmt="-o",
        color="#1f77b4",
        ecolor="#4c72b0",
        elinewidth=1.5,
        capsize=5,
        linewidth=2,
        markersize=7,
        label="Mean QBER (±1 SD)",
    )
    ax.axhline(
        y=qber_threshold,
        color="#d62728",
        linestyle="--",
        linewidth=1.6,
        label=f"Educational QBER Threshold ({qber_threshold:.0f}%)",
    )

    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Eve Interception Probability (%)", fontsize=11)
    ax.set_ylabel("Mean QBER (%)", fontsize=11)
    ax.set_xticks(x_pct.tolist())
    ax.set_ylim(bottom=0)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    return fig


def plot_qber_distribution(
    detailed_df: pd.DataFrame, qber_threshold: float = 11.0
) -> Figure:
    """Plot a box plot of trial-level QBER distributions per interception probability."""
    _validate_columns(
        detailed_df,
        {"interception_probability", "qber"},
        "plot_qber_distribution",
    )
    title = "Trial-Level QBER Distribution by Eve Interception Probability"
    valid = detailed_df.dropna(subset=["qber"])
    if valid.empty:
        return _empty_figure(title, "No valid QBER trials available.")

    probs = sorted(valid["interception_probability"].unique())
    groups = [
        valid.loc[valid["interception_probability"] == p, "qber"]
        .astype(float)
        .tolist()
        for p in probs
    ]
    labels = [f"{p * 100:.0f}%" for p in probs]

    fig = Figure(figsize=(8, 5), dpi=120)
    ax = fig.add_subplot(111)
    bp = ax.boxplot(
        groups,
        tick_labels=labels,
        showfliers=True,
        patch_artist=True,
        boxprops={"facecolor": "#aec7e8", "edgecolor": "#1f77b4", "linewidth": 1.4},
        medianprops={"color": "#ff7f0e", "linewidth": 2.0},
        flierprops={"marker": "o", "markerfacecolor": "#d62728", "markersize": 5},
    )
    _ = bp
    ax.axhline(
        y=qber_threshold,
        color="#d62728",
        linestyle="--",
        linewidth=1.5,
        label=f"Educational QBER Threshold ({qber_threshold:.0f}%)",
    )

    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Eve Interception Probability", fontsize=11)
    ax.set_ylabel("QBER (%)", fontsize=11)
    ax.set_ylim(bottom=0)
    ax.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    return fig


def plot_security_verdicts(detailed_df: pd.DataFrame) -> Figure:
    """Plot stacked bar chart of Secure vs. Insecure trial percentages."""
    _validate_columns(
        detailed_df,
        {"interception_probability", "security_verdict"},
        "plot_security_verdicts",
    )
    title = "Security Verdict Distribution by Eve Interception Probability"
    if detailed_df.empty:
        return _empty_figure(title, "No trial verdict data available.")

    probs = sorted(detailed_df["interception_probability"].unique())
    labels = [f"{p * 100:.0f}%" for p in probs]
    secure_pcts: list[float] = []
    insecure_pcts: list[float] = []
    insufficient_pcts: list[float] = []

    for p in probs:
        sub = detailed_df[detailed_df["interception_probability"] == p]
        verdicts = sub["security_verdict"].astype(str)
        total = len(sub)
        secure_pcts.append((verdicts.str.startswith("SECURE").sum() / total) * 100.0)
        insecure_pcts.append(((verdicts == "INSECURE").sum() / total) * 100.0)
        insufficient_pcts.append(
            ((verdicts == "INSUFFICIENT_DATA").sum() / total) * 100.0
        )

    x = np.arange(len(probs))
    fig = Figure(figsize=(8, 5), dpi=120)
    ax = fig.add_subplot(111)

    ax.bar(x, secure_pcts, width=0.55, color="#2ca02c", label="Secure")
    ax.bar(
        x,
        insecure_pcts,
        width=0.55,
        bottom=secure_pcts,
        color="#d62728",
        label="Insecure",
    )
    if any(val > 0 for val in insufficient_pcts):
        bottoms = [s + i for s, i in zip(secure_pcts, insecure_pcts)]
        ax.bar(
            x,
            insufficient_pcts,
            width=0.55,
            bottom=bottoms,
            color="#7f7f7f",
            label="Insufficient Data",
        )

    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Eve Interception Probability", fontsize=11)
    ax.set_ylabel("Percentage of Trials (%)", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 105)
    ax.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()
    return fig


def plot_sifted_key_length(summary_df: pd.DataFrame) -> Figure:
    """Plot average sifted key length across Eve interception probabilities."""
    _validate_columns(
        summary_df,
        {"interception_probability", "mean_sifted_key_length"},
        "plot_sifted_key_length",
    )
    title = "Average Sifted Key Length vs. Eve Interception Probability"
    if summary_df.empty:
        return _empty_figure(title, "No summary data available.")

    ordered = summary_df.sort_values("interception_probability")
    labels = [f"{p * 100:.0f}%" for p in ordered["interception_probability"]]
    means = ordered["mean_sifted_key_length"].astype(float).tolist()
    x = np.arange(len(labels))

    fig = Figure(figsize=(8, 5), dpi=120)
    ax = fig.add_subplot(111)
    bars = ax.bar(x, means, width=0.55, color="#17becf", edgecolor="#0e7c86")

    for bar, val in zip(bars, means):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + max(means) * 0.015 if max(means) > 0 else 0.5,
            f"{val:.1f}",
            ha="center",
            va="bottom",
            fontsize=9.5,
        )

    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Eve Interception Probability", fontsize=11)
    ax.set_ylabel("Mean Sifted Key Length (bits)", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, max(means) * 1.15 if max(means) > 0 else 10)
    ax.grid(True, axis="y", linestyle=":", alpha=0.6)
    fig.tight_layout()
    return fig


def plot_verification_errors(detailed_df: pd.DataFrame) -> Figure:
    """Plot trial-level verification error counts across interception probabilities."""
    _validate_columns(
        detailed_df,
        {"interception_probability", "verification_errors"},
        "plot_verification_errors",
    )
    title = "Verification Errors Across Eve Interception Probabilities"
    valid = detailed_df.dropna(subset=["verification_errors"])
    if valid.empty:
        return _empty_figure(title, "No verification error data available.")

    probs = sorted(valid["interception_probability"].unique())
    groups = [
        valid.loc[valid["interception_probability"] == p, "verification_errors"]
        .astype(float)
        .tolist()
        for p in probs
    ]
    labels = [f"{p * 100:.0f}%" for p in probs]
    means = [float(np.mean(g)) for g in groups]

    fig = Figure(figsize=(8, 5), dpi=120)
    ax = fig.add_subplot(111)
    ax.boxplot(
        groups,
        tick_labels=labels,
        showfliers=True,
        patch_artist=True,
        boxprops={"facecolor": "#fdd0a2", "edgecolor": "#e6550d", "linewidth": 1.3},
        medianprops={"color": "#a63603", "linewidth": 2.0},
        flierprops={"marker": "o", "markerfacecolor": "#d62728", "markersize": 5},
    )
    ax.plot(
        range(1, len(probs) + 1),
        means,
        marker="D",
        color="#1f77b4",
        linestyle="-",
        linewidth=1.5,
        markersize=6,
        label="Mean Verification Errors",
    )

    ax.set_title(title, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Eve Interception Probability", fontsize=11)
    ax.set_ylabel("Number of Verification Errors", fontsize=11)
    ax.set_ylim(bottom=0)
    ax.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    return fig


def save_all_charts(
    detailed_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    output_dir: str | Path = "outputs/charts",
) -> list[Path]:
    """Generate all 5 BB84 analysis charts and save them as PNG files."""
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    chart_specs = [
        ("qber_vs_interception.png", plot_qber_vs_interception(summary_df)),
        ("qber_distribution.png", plot_qber_distribution(detailed_df)),
        ("security_verdict_distribution.png", plot_security_verdicts(detailed_df)),
        ("sifted_key_length.png", plot_sifted_key_length(summary_df)),
        ("verification_errors.png", plot_verification_errors(detailed_df)),
    ]

    saved_paths: list[Path] = []
    for filename, fig in chart_specs:
        out_path = target_dir / filename
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        saved_paths.append(out_path)

    return saved_paths
