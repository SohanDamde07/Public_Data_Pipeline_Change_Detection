import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd


def record_volume_chart(history_df):
    """Create a chart showing record counts over pipeline runs."""
    chart_data = history_df.sort_values("run_id")

    fig, ax = plt.subplots(figsize=(9, 4))
    sns.lineplot(
        data=chart_data,
        x="run_id",
        y="current_count",
        marker="o",
        ax=ax
    )
    ax.set_title("Record Volume Across Pipeline Runs")
    ax.set_xlabel("Run ID")
    ax.set_ylabel("Current Record Count")
    fig.tight_layout()
    return fig


def numeric_distribution_chart(dataframe, column):
    """Create a histogram for a selected numeric field."""
    fig, ax = plt.subplots(figsize=(8, 4))
    sns.histplot(data=dataframe, x=column, kde=True, ax=ax)
    ax.set_title(f"Distribution of {column}")
    fig.tight_layout()
    return fig
