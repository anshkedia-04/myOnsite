# app.py
"""
Streamlit UI for AI Product Intelligence system (clean design + comparison).
"""

import streamlit as st
import json, os, subprocess
import plotly.graph_objects as go
import pandas as pd

st.set_page_config(page_title="AI Product Intelligence Demo", layout="wide")
st.title("🛍️ AI Product Intelligence — Demo")

# --- Controls ---
col1, col2 = st.columns([1,1])
with col1:
    if st.button("🔄 Re-run analysis", use_container_width=True):
        st.info("Running monitor_analyze.py ...")
        subprocess.run(["python", "monitor_analyze.py"])
        st.success("Analysis re-run completed.")
with col2:
    st.write("Tip: Re-run after re-scraping if you modify inputs.")

ANALYSIS_JSON = "analysis.json"
if not os.path.exists(ANALYSIS_JSON):
    st.warning("No analysis found. Please run pipeline first.")
    st.stop()

with open(ANALYSIS_JSON, "r", encoding="utf8") as f:
    analysis = json.load(f)

products = analysis.get("products", {})
if not products:
    st.info("No products in analysis.json.")
    st.stop()

# --- Product Display ---
st.markdown("## 📦 Products")

for title, meta in products.items():
    with st.container():
        st.markdown(f"### {title}")
        cols = st.columns([2,1])

        # LEFT: details + chart
        with cols[0]:
            st.metric("💲 Latest Price", f"${meta.get('latest_price',0):.2f}")
            if meta.get("anomaly"):
                st.error("⚠️ Price anomaly detected")

            # Sentiment
            ss = meta.get("sentiment_summary", {})
            st.metric("😊 Avg Sentiment", round(float(ss.get("avg_score",0.0)),3), help="Compound sentiment score")
            st.write(f"📝 Reviews analyzed: {ss.get('count',0)}")

            # Specs (availability or attributes)
            if "specs" in meta:
                st.write(f"📋 Specs: {meta['specs']}")

            # Collapsible Review synthesis
            with st.expander("🔍 Review Synthesis", expanded=False):
                st.write(meta.get("review_summary") or "No reviews available")

            # Price history chart
            history = meta.get("price_history", [])
            forecast = meta.get("forecast", [])

            fig = go.Figure()
            if history:
                fig.add_trace(go.Scatter(y=history, mode="lines+markers", name="History"))
            if forecast:
                fx = list(range(len(history), len(history)+len(forecast)))
                fig.add_trace(go.Scatter(y=forecast, x=fx, mode="lines+markers", 
                                         name="Forecast", line=dict(dash="dash")))
            fig.update_layout(
                title=f"📈 Price Trend for {title}",
                xaxis_title="Time (index)",
                yaxis_title="Price",
                template="plotly_white",
                margin=dict(l=20,r=20,t=40,b=20),
                height=300
            )
            st.plotly_chart(fig, use_container_width=True)

        # RIGHT: actions
        with cols[1]:
            if st.button("⭐ Add to Watchlist", key=f"watch_{title}", use_container_width=True):
                st.success(f"{title} added to watchlist (demo).")
            st.text("🔗 Shareable link")
            st.code(f"#{title.replace(' ','_')}")

        st.divider()

# --- Product Comparison ---
st.markdown("## 🔍 Compare Products")

all_titles = list(products.keys())
if len(all_titles) >= 2:
    c1, c2 = st.columns(2)
    with c1:
        p1 = st.selectbox("Choose first product", all_titles, key="p1")
    with c2:
        p2 = st.selectbox("Choose second product", all_titles, key="p2")

    if p1 and p2 and p1 != p2:
        meta1 = products[p1]
        meta2 = products[p2]

        comparison_df = pd.DataFrame({
            "Metric": ["Latest Price", "Avg Sentiment", "Reviews", "Specs"],
            p1: [
                f"${meta1.get('latest_price',0):.2f}",
                round(float(meta1.get("sentiment_summary",{}).get("avg_score",0.0)),3),
                meta1.get("sentiment_summary",{}).get("count",0),
                meta1.get("specs","N/A")
            ],
            p2: [
                f"${meta2.get('latest_price',0):.2f}",
                round(float(meta2.get("sentiment_summary",{}).get("avg_score",0.0)),3),
                meta2.get("sentiment_summary",{}).get("count",0),
                meta2.get("specs","N/A")
            ]
        })

        st.table(comparison_df)
    else:
        st.info("Select two different products to compare.")
else:
    st.info("Need at least 2 products for comparison.")

# --- Notes ---
st.markdown("### ℹ️ Notes")
st.info("""
This demo simulates:
- Intelligent crawling (UA rotation, delays, block detection),
- Real-time monitoring (re-run button),
- Multi-dimensional analysis (price trends, anomaly detection, sentiment, review synthesis),
- Side-by-side comparison for decision support.

👉 For production: integrate Playwright/rotating proxies, CAPTCHA solvers, LLM-based review summarization, and advanced forecasting.
""")
