# monitor_analyze.py
"""
Reads products.csv and reviews.csv, computes:
- sentiment summary (VADER)
- simple price forecast (linear regression on synthetic history)
- simple extractive review synthesis
- anomaly detection (z-score)
Writes analysis.json consumed by Streamlit UI.
"""

import pandas as pd
import numpy as np
import json, os
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from sklearn.linear_model import LinearRegression

PRODUCTS_CSV = "products.csv"
REVIEWS_CSV = "reviews.csv"
ANALYSIS_JSON = "analysis.json"

analyzer = SentimentIntensityAnalyzer()

def load_products():
    if not os.path.exists(PRODUCTS_CSV):
        raise FileNotFoundError("products.csv not found; run scrape_advanced.py first.")
    df = pd.read_csv(PRODUCTS_CSV, parse_dates=["timestamp"])
    return df

def load_reviews():
    if not os.path.exists(REVIEWS_CSV):
        return pd.DataFrame(columns=["timestamp","url","title","review"])
    df = pd.read_csv(REVIEWS_CSV, header=0)
    if "review" not in df.columns:
        # header may be missing: try fallback
        df.columns = ["timestamp","url","title","review"]
    return df

def sentiment_summary(rev_df):
    if rev_df.empty:
        return []
    rev_df = rev_df.copy()
    rev_df["score"] = rev_df["review"].astype(str).apply(lambda t: analyzer.polarity_scores(t)["compound"])
    grp = rev_df.groupby("title")["score"].agg(["count","mean"]).reset_index().rename(columns={"mean":"avg_score"})
    return grp.to_dict(orient="records")

def simple_review_synthesis(rev_df, title, top_n=2):
    rows = rev_df[rev_df["title"] == title]["review"].astype(str).tolist()
    if not rows:
        return ""
    scored = [(r, analyzer.polarity_scores(r)["compound"]) for r in rows]
    scored_sorted = sorted(scored, key=lambda x: abs(x[1]), reverse=True)
    top = [r for r,_ in scored_sorted[:top_n]]
    return " / ".join(top)

def price_forecast_linear(prices):
    # If not enough points, create a tiny synthetic history and do regression on that
    if len(prices) < 2:
        # produce flat future equal to last price
        return [float(prices[-1])]*3 if prices else []
    # use true linear regression on existing list
    X = np.arange(len(prices)).reshape(-1,1)
    y = np.array(prices, dtype=float)
    model = LinearRegression().fit(X,y)
    future_x = np.arange(len(prices), len(prices)+3).reshape(-1,1)
    preds = model.predict(future_x).tolist()
    return [float(round(p,2)) for p in preds]

def detect_anomaly(prices):
    if len(prices) < 4:
        return False
    arr = np.array(prices, dtype=float)
    mean = arr.mean()
    std = arr.std(ddof=0)
    if std == 0:
        return False
    z = (arr - mean) / std
    return bool(np.any(np.abs(z) > 2.5))

def build_analysis():
    prod = load_products()
    rev = load_reviews()
    analysis = {"products":{}}
    # Group by product title
    for title, g in prod.groupby("title"):
        prices = g["price"].astype(float).tolist()
        # For demo: if only one point exists, synthesize a tiny history to make trend/forecast meaningful
        if len(prices) == 1:
            base = prices[0]
            prices = [round(base - 8,2), round(base,2), round(base + 5,2)]
        latest_price = float(prices[-1]) if prices else 0.0
        forecast = price_forecast_linear(prices)
        anomaly = detect_anomaly(prices)
        review_summary = simple_review_synthesis(rev, title)
        # sentiment summary record for this title
        sent_records = sentiment_summary(rev)
        sent_for_title = next((s for s in sent_records if s["title"]==title), {"count":0,"avg_score":0.0})
        analysis["products"][title] = {
            "latest_price": latest_price,
            "price_history": prices,
            "forecast": forecast,
            "anomaly": anomaly,
            "review_summary": review_summary,
            "sentiment_summary": sent_for_title
        }
    # write JSON
    with open(ANALYSIS_JSON, "w", encoding="utf8") as f:
        json.dump(analysis, f, indent=2)
    print("Wrote", ANALYSIS_JSON)

if __name__ == "__main__":
    build_analysis()
