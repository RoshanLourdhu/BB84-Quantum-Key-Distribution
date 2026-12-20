"""Unit tests for visualization/charts.py."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from matplotlib.figure import Figure

from visualization.charts import (
    plot_qber_distribution,
    plot_qber_vs_interception,
    plot_security_verdicts,
    plot_sifted_key_length,
    plot_verification_errors,
    save_all_charts,
)


def _sample_detailed_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "interception_probability": 0.0,
                "qber": 0.0,
                "security_verdict": "SECURE (WITHIN THE SIMULATOR'S EDUCATIONAL THRESHOLD)",
                "verification_errors": 0,
            },
            {
                "interception_probability": 0.0,
                "qber": 2.0,
                "security_verdict": "SECURE (WITHIN THE SIMULATOR'S EDUCATIONAL THRESHOLD)",
                "verification_errors": 1,
            },
            {
                "interception_probability": 0.5,
                "qber": 12.5,
                "security_verdict": "INSECURE",
                "verification_errors": 4,
            },
            {
                "interception_probability": 1.0,
                "qber": 25.0,
                "security_verdict": "INSECURE",
                "verification_errors": 8,
            },
        ]
    )


def _sample_summary_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "interception_probability": 0.0,
                "mean_qber": 1.0,
                "std_qber": 1.414,
                "mean_sifted_key_length": 128.0,
            },
            {
                "interception_probability": 0.5,
                "mean_qber": 12.5,
                "std_qber": 0.0,
                "mean_sifted_key_length": 130.5,
            },
            {
                "interception_probability": 1.0,
                "mean_qber": 25.0,
                "std_qber": 3.5,
                "mean_sifted_key_length": 126.0,
            },
        ]
    )


class TestVisualizations:
    """Tests for BB84 Matplotlib visualization functions."""

    def test_all_functions_return_matplotlib_figure(self) -> None:
        detailed_df = _sample_detailed_df()
        summary_df = _sample_summary_df()

        figs = [
            plot_qber_vs_interception(summary_df),
            plot_qber_distribution(detailed_df),
            plot_security_verdicts(detailed_df),
            plot_sifted_key_length(summary_df),
            plot_verification_errors(detailed_df),
        ]
        for fig in figs:
            assert isinstance(fig, Figure)
            assert len(fig.axes) == 1

    def test_empty_dataframes_handled_gracefully(self) -> None:
        empty_summary = pd.DataFrame(
            columns=["interception_probability", "mean_qber", "std_qber", "mean_sifted_key_length"]
        )
        empty_detailed = pd.DataFrame(
            columns=["interception_probability", "qber", "security_verdict", "verification_errors"]
        )

        for fig in (
            plot_qber_vs_interception(empty_summary),
            plot_qber_distribution(empty_detailed),
            plot_security_verdicts(empty_detailed),
            plot_sifted_key_length(empty_summary),
            plot_verification_errors(empty_detailed),
        ):
            assert isinstance(fig, Figure)

    def test_missing_required_columns_raise_value_error(self) -> None:
        bad_df = pd.DataFrame({"wrong_col": [1, 2]})

        with pytest.raises(ValueError, match="missing"):
            plot_qber_vs_interception(bad_df)
        with pytest.raises(ValueError, match="missing"):
            plot_qber_distribution(bad_df)
        with pytest.raises(ValueError, match="missing"):
            plot_security_verdicts(bad_df)
        with pytest.raises(ValueError, match="missing"):
            plot_sifted_key_length(bad_df)
        with pytest.raises(ValueError, match="missing"):
            plot_verification_errors(bad_df)

    def test_nan_qber_values_do_not_crash(self) -> None:
        detailed_nan = pd.DataFrame(
            [
                {
                    "interception_probability": 0.0,
                    "qber": np.nan,
                    "security_verdict": "INSUFFICIENT_DATA",
                    "verification_errors": 0,
                },
                {
                    "interception_probability": 1.0,
                    "qber": 22.0,
                    "security_verdict": "INSECURE",
                    "verification_errors": 5,
                },
            ]
        )
        summary_nan = pd.DataFrame(
            [
                {
                    "interception_probability": 0.0,
                    "mean_qber": np.nan,
                    "std_qber": np.nan,
                    "mean_sifted_key_length": 2.0,
                },
                {
                    "interception_probability": 1.0,
                    "mean_qber": 22.0,
                    "std_qber": np.nan,
                    "mean_sifted_key_length": 100.0,
                },
            ]
        )

        assert isinstance(plot_qber_vs_interception(summary_nan), Figure)
        assert isinstance(plot_qber_distribution(detailed_nan), Figure)
        assert isinstance(plot_security_verdicts(detailed_nan), Figure)

        # All-NaN QBER should also return a clean placeholder Figure without crashing.
        all_nan_summary = summary_nan.assign(mean_qber=np.nan)
        all_nan_detailed = detailed_nan.assign(qber=np.nan)
        assert isinstance(plot_qber_vs_interception(all_nan_summary), Figure)
        assert isinstance(plot_qber_distribution(all_nan_detailed), Figure)

    def test_charts_use_actual_dataframe_values(self) -> None:
        summary_df = pd.DataFrame(
            [
                {
                    "interception_probability": 0.25,
                    "mean_qber": 7.5,
                    "std_qber": 1.0,
                    "mean_sifted_key_length": 142.0,
                },
                {
                    "interception_probability": 0.75,
                    "mean_qber": 19.25,
                    "std_qber": 2.0,
                    "mean_sifted_key_length": 136.0,
                },
            ]
        )
        fig_qber = plot_qber_vs_interception(summary_df)
        ax_qber = fig_qber.axes[0]
        # First line in errorbar plot holds the plotted (x, y) data points.
        line = ax_qber.lines[0]
        assert list(line.get_xdata()) == [25.0, 75.0]
        assert list(line.get_ydata()) == [7.5, 19.25]

        fig_sifted = plot_sifted_key_length(summary_df)
        ax_sifted = fig_sifted.axes[0]
        heights = [patch.get_height() for patch in ax_sifted.patches]
        assert heights == [142.0, 136.0]

    def test_save_all_charts_creates_five_png_files(self, tmp_path) -> None:
        paths = save_all_charts(
            _sample_detailed_df(), _sample_summary_df(), output_dir=tmp_path
        )
        assert len(paths) == 5
        for path in paths:
            assert path.exists()
            assert path.suffix == ".png"
            assert path.stat().st_size > 0
