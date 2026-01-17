import argparse
import glob
from pathlib import Path
from collections import Counter

import pandas as pd
import matplotlib.pyplot as plt

from src.config import CLEAN_DATA_DIR


# ---------------------------
# Data Loading
# ---------------------------
def load_city_datasets(search_term: str) -> pd.DataFrame:
    """
    Load parquet files for a search term across cities.
    
    Each city dataset is merged into a single DataFrame
    """
    files = glob.glob(str(CLEAN_DATA_DIR / f"{search_term}_*.parquet"))

    if not files:
        raise FileNotFoundError(f"No datasets found for '{search_term}'")

    dataframes = []

    for file in files:
        df = pd.read_parquet(file)
        # Extract city identifier from filename
        city = Path(file).stem.split("_")[-1]
        df["city_slug"] = city
        dataframes.append(df)

    # Combine all cities into one DataFrame
    df_all = pd.concat(dataframes, ignore_index=True)

    # Ensure numeric columns are truly numeric for analysis
    df_all["price_value"] = pd.to_numeric(df_all["price_value"], errors="coerce")
    df_all["rating"] = pd.to_numeric(df_all["rating"], errors="coerce")

    return df_all


# ---------------------------
# Summary Statistics
# ---------------------------
def summary_statistics(df: pd.DataFrame):
    """
    Display high-level descriptive statistics for price and rating.
    """
    print("\nSummary Statistics")
    print(df[["price_value", "rating"]].describe())


# ---------------------------
# Distribution Plots
# ---------------------------
def plot_distributions(df: pd.DataFrame, title: str):
    """
    Visualize the distribution of prices and ratings.
    Useful for identifying skew, outliers, and data quality issues.
    """
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))

    # Price histogram
    df["price_value"].dropna().plot(
        kind="hist", bins=50, ax=axes[0], title="Price Distribution"
    )
    axes[0].set_xlabel("Price (₹)")

    # Rating histogram
    df["rating"].dropna().plot(
        kind="hist", bins=20, ax=axes[1], title="Rating Distribution"
    )
    axes[1].set_xlabel("Rating")

    fig.suptitle(title)
    plt.tight_layout()
    plt.show()


# ---------------------------
# City-Level Analysis
# ---------------------------
def city_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate listings by city to compare market activity,
    pricing levels, and supplier diversity.
    """
    summary = (
        df.groupby("city_slug")
        .agg(
            listings=("price_value", "count"),
            avg_price=("price_value", "mean"),
            suppliers=("company", "nunique"),
        )
        .round(2)
        .sort_values("listings", ascending=False)
    )

    print("\nCity-wise Summary")
    print(summary)
    
    # Visual comparison across cities
    summary.plot(kind="bar", subplots=True, figsize=(10, 8), legend=False, rot=45)
    plt.tight_layout()
    plt.show()

    return summary


# ---------------------------
# Data Quality Checks
# ---------------------------
def data_quality_report(df: pd.DataFrame):
    """
    Data quality diagnostics to identify missing,
    invalid, or suspicious values.
    """
    report = {
        "missing_price_pct": df["price_value"].isna().mean() * 100,
        "missing_rating_pct": df["rating"].isna().mean() * 100,
        "zero_or_negative_prices": (df["price_value"] <= 0).sum(),
        "invalid_ratings": ((df["rating"] < 0) | (df["rating"] > 5)).sum(),
    }

    print("\nData Quality Report")
    for k, v in report.items():
        print(f"{k}: {round(v, 2)}")

    return report


# ---------------------------
# Keyword Analysis
# ---------------------------
def top_product_keywords(df: pd.DataFrame, top_n: int = 15):
    """
    Identify the most frequent keywords appearing in product names.
    Helps understand product positioning and catalog focus.
    """
    names = df["name"].dropna().str.lower().str.split()
    
    # Flatten all tokens and ignore very short words
    all_words = [word for tokens in names for word in tokens if len(word) > 3]

    counter = Counter(all_words)
    common = counter.most_common(top_n)

    print("\nMost Common Product Keywords")
    for word, count in common:
        print(f"{word}: {count}")

    return common


# ---------------------------
# Insight Generation
# ---------------------------
def generate_insights(df: pd.DataFrame, city_summary_df: pd.DataFrame):
    """
    Generate insights based on observed patterns.
    """
    insights = []

    # Price variation across cities
    price_std = city_summary_df["avg_price"].std()
    if price_std > 0:
        insights.append(
            "There is noticeable price variation across cities, indicating regional pricing differences."
        )

    # Market activity concentration
    top_city = city_summary_df.index[0]
    insights.append(
        f"{top_city} has the highest number of listings, suggesting higher market activity."
    )

    # Overall rating signal
    if df["rating"].mean() < 4:
        insights.append(
            "Average ratings are below 4, which may indicate quality or service issues across suppliers."
        )

    print("\nKey Insights")
    for i, insight in enumerate(insights, 1):
        print(f"{i}. {insight}")

    return insights


# ---------------------------
# Focused Product Analysis
# ---------------------------
def filter_by_focus(df: pd.DataFrame, focus: str) -> pd.DataFrame:
    """
    Filter dataset to listings containing a specific keyword
    for targeted drill-down analysis.
    """
    focus = focus.lower()
    df_focus = df[df["name"].str.lower().str.contains(focus, na=False)]

    print(f"\nFocus Analysis: '{focus}' ({len(df_focus)} listings)")
    return df_focus


def plot_focus_city_prices(df_focus: pd.DataFrame, focus: str):
    """
    Compare average prices across cities for a focused product segment.
    """
    summary = (
        df_focus.groupby("city_slug")["price_value"]
        .mean()
        .sort_values()
        .round(2)
    )

    print(f"\nAverage Price by City for '{focus}'")
    print(summary)

    summary.plot(kind="bar", figsize=(8, 4), title=f"Avg Price — {focus}")
    plt.ylabel("Price (₹)")
    plt.tight_layout()
    plt.show()


def generate_focus_insights(df_focus: pd.DataFrame, focus: str):
    """
    Generate summary insights for a specific product focus,
    including representative pricing examples.
    """
    
    avg_price = df_focus["price_value"].mean()
    avg_rating = df_focus["rating"].mean()

    df_focus = df_focus.copy()
    df_focus["price_diff"] = (df_focus["price_value"] - avg_price).abs()
    
    # Pick listing closest to average price
    representative = df_focus.sort_values("price_diff").iloc[0]

    print("\nFocused Insights")
    print(f"- Average price for '{focus}': ₹{round(avg_price, 2)}")
    print(f"- Average rating for '{focus}': {round(avg_rating, 2)}")
    print(
        f"- A representative listing near the average price is from "
        f"'{representative['company']}' in {representative['city_slug']} "
        f"priced at ₹{round(representative['price_value'], 2)} "
        f"with rating of {representative['rating']}"
    )


# ---------------------------
# Hypothesis Testing
# ---------------------------
def rating_price_hypothesis(df: pd.DataFrame):
    """
    Explore whether higher-priced suppliers tend to have better ratings.
    """
    df_valid = df[df["price_value"].notna() & df["rating"].notna()]

    supplier_summary = (
        df_valid.groupby("company")
        .agg(
            avg_price=("price_value", "mean"),
            avg_rating=("rating", "mean"),
        )
    )
    
    print(f"\nRating price hypothesis:\n")
    print(supplier_summary)
    plt.figure(figsize=(6, 4))
    plt.scatter(
        supplier_summary["avg_price"],
        supplier_summary["avg_rating"],
        alpha=0.6
    )
    plt.xlabel("Average Price (₹)")
    plt.ylabel("Average Rating")
    plt.title("Supplier Rating vs Price")
    plt.tight_layout()
    plt.show()

    # Correlation analysis
    corr = supplier_summary["avg_price"].corr(supplier_summary["avg_rating"])
    print(f"Observed correlation between price and rating: {round(corr, 2)}")

    if abs(corr) < 0.2:
        print("Interpretation: Very weak relationship.")
    elif abs(corr) < 0.5:
        print("Interpretation: Moderate relationship.")
    else:
        print("Interpretation: Strong relationship.")


# ---------------------------
# CLI
# ---------------------------
def parse_args():
    """
    Parse command-line arguments for EDA execution.
    """
    parser = argparse.ArgumentParser(description="Marketplace Exploratory Data Analysis")
    parser.add_argument("search_term", help="Search term (e.g. phones, ac)")
    parser.add_argument(
        "--focus",
        help="Optional product focus for drill-down analysis (e.g. iphone)"
    )
    return parser.parse_args()


def main():
    """
    Orchestrates the full EDA workflow based on CLI inputs.
    """
    args = parse_args()

    print(f"Running EDA for '{args.search_term}'")
    df = load_city_datasets(args.search_term)

    if args.focus:
        df_focus = filter_by_focus(df, args.focus)
        if not df_focus.empty:
            plot_focus_city_prices(df_focus, args.focus)
            generate_focus_insights(df_focus, args.focus)
    else :
            summary_statistics(df)
            plot_distributions(df, args.search_term.capitalize())

            city_df = city_summary(df)
            data_quality_report(df)
            top_product_keywords(df)

            generate_insights(df, city_df)
            rating_price_hypothesis(df)

    print("EDA complete")


if __name__ == "__main__":
    main()