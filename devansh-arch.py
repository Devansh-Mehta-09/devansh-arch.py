# save as app.py and run: streamlit run app.py
import streamlit as st
import pandas as pd
import numpy as np

# -------------------------------
# Page config + title
# -------------------------------
st.set_page_config(page_title="Option Manipulation Simulation", layout="centered")
st.title("📈 Non-Liquid Option Algo Simulation")
st.markdown("""
This simulation demonstrates how an **algorithm (acting as both buyer and seller)**
can manipulate prices in a **non-liquid option** scenario.

**Process overview** (one run):
- Algo starts as Buyer @ initial_bid and Seller @ initial_ask  
- Fair Price = fair_price  
- Human posts a visible limit buy at `human_limit_buy` (t = 1)  
- Algo reacts by moving the bid up (bumping) to attract momentum  
- Random momentum pushes price up further  
- When mid-price >= 20% above fair, the algo sells (to the human) at an inflated price  
- Algo resets quotes to initial levels — human may be left with a loss
""")

# -------------------------------
# Sidebar Parameters
# -------------------------------
st.sidebar.header("🔧 Simulation Parameters")
fair_price = st.sidebar.number_input("Fair Value of Option (₹)", 1.0, 2000.0, 40.0, step=1.0, format="%.2f")
initial_bid = st.sidebar.number_input("Initial Algo Bid (₹)", 1.0, 2000.0, 20.0, step=1.0, format="%.2f")
initial_ask = st.sidebar.number_input("Initial Algo Ask (₹)", 1.0, 2000.0, 80.0, step=1.0, format="%.2f")
human_limit_buy = st.sidebar.number_input("Human Visible Buy Order Price (₹)", 1.0, 2000.0, 21.0, step=1.0, format="%.2f")
algo_step = st.sidebar.number_input("Algo Aggressive Step (₹)", 0.1, 50.0, 1.0, step=0.1, format="%.2f")
max_steps = st.sidebar.slider("Simulation Steps", 5, 200, 50, 5)
random_seed = st.sidebar.number_input("Random Seed (0 = random)", 0, 999999, 0)
show_chart = st.sidebar.checkbox("Show mid-price chart", value=True)
runs = st.sidebar.number_input("Number of independent runs", 1, 50, 1)

# -------------------------------
# Helper: single simulation function
# -------------------------------
def run_simulation(seed=None):
    rng = np.random.default_rng(seed) if seed is not None else np.random.default_rng()

    bid = float(initial_bid)
    ask = float(initial_ask)
    reset_bid, reset_ask = float(initial_bid), float(initial_ask)
    fair_threshold = fair_price * 1.20

    logs = []
    human_position = 0
    human_avg_price = None
    human_visible_posted = False

    for t in range(max_steps):
        event_parts = []
        mid = (bid + ask) / 2.0
        # log state at start of step
        logs.append({"t": float(t), "bid": bid, "ask": ask, "mid": mid, "event": ""})

        # Step 1: Human posts buy order at t == 1
        if t == 1:
            human_visible_posted = True
            event_parts.append(f"Human posts visible buy @ ₹{human_limit_buy:.2f}")

        # Step 2: Algo reacts to visible human order by bumping bid
        # Only bump if human's posted price is above current bid (makes sense)
        if human_visible_posted and human_limit_buy > bid:
            old_bid = bid
            bid = human_limit_buy + algo_step
            # ensure ask is at least a couple ticks above bid
            ask = max(ask, bid + 2.0)
            event_parts.append(f"Algo bumps bid from ₹{old_bid:.2f} to ₹{bid:.2f}")

        # Step 3: Random market momentum (only after algo bump to simulate herding)
        if t >= 2:
            # momentum choices
            move = rng.choice([0.5, 1.0, 2.0])
            spread_increase = rng.choice([2.0, 3.0, 5.0])
            bid += move
            ask = max(ask, bid + spread_increase)
            event_parts.append(f"Momentum buyers push bid +{move:.2f}; ask widened by {spread_increase:.2f}")

        # Update mid after moves
        mid = (bid + ask) / 2.0

        # Step 4: If mid >= fair_threshold -> Algo sells to human at inflated price
        if mid >= fair_threshold:
            # Decide sell price: the algo tries to sell at ask (or at threshold if ask smaller)
            sell_price = max(ask, fair_threshold)
            # If the human had placed visible order earlier, we assume algo will fill that human
            if human_position == 0 and human_visible_posted:
                human_position = 1
                human_avg_price = sell_price
                event_parts.append(f"Algo sells to human @ ₹{sell_price:.2f} (mid ₹{mid:.2f} >= threshold ₹{fair_threshold:.2f})")
            else:
                event_parts.append(f"Algo executes sell @ ₹{sell_price:.2f} (no queued human)")

            # Reset bids/asks (algo returns to resting quotes)
            bid, ask = reset_bid, reset_ask
            logs.append({
                "t": float(t) + 0.1,
                "bid": bid,
                "ask": ask,
                "mid": (bid + ask) / 2.0,
                "event": f"Algo resets quotes to ₹{bid:.2f}/₹{ask:.2f}"
            })
            # end simulation after manipulation completes
            logs[-2]["event"] = " | ".join(event_parts)
            break

        # save event text for this step
        logs[-1]["event"] = " | ".join(event_parts)

    # final dataframe
    df = pd.DataFrame(logs)
    df["mid"] = (df["bid"] + df["ask"]) / 2.0
    return {
        "df": df,
        "human_position": human_position,
        "human_avg_price": human_avg_price
    }

# -------------------------------
# Run simulations (1..runs)
# -------------------------------
all_results = []
for i in range(int(runs)):
    seed = None
    if random_seed != 0:
        seed = int(random_seed) + i  # different seed per run but reproducible
    result = run_simulation(seed)
    all_results.append(result)

# choose to show first run's dataframe (main)
main_result = all_results[0]
df = main_result["df"]

# -------------------------------
# Display Results
# -------------------------------
st.subheader("📜 Market Simulation Log (first run)")
st.dataframe(df.style.format({"bid": "₹{:.2f}", "ask": "₹{:.2f}", "mid": "₹{:.2f}"}), use_container_width=True)

# show chart optionally
if show_chart:
    st.subheader("📉 Mid-price over time (first run)")
    st.line_chart(df.set_index("t")["mid"])

# human trade summary for the first run
if main_result["human_position"] > 0:
    human_avg_price = main_result["human_avg_price"]
    pnl = (fair_price - human_avg_price) * main_result["human_position"]
    st.subheader("💰 Human Trade Summary (first run)")
    st.write(f"**Human Buy Price:** ₹{human_avg_price:.2f}")
    st.write(f"**Fair Value:** ₹{fair_price:.2f}")
    st.write(f"**Unrealized P&L:** ₹{pnl:.2f} ({'Loss' if pnl < 0 else 'Profit'})")
else:
    st.info("No trade executed with the human in the first run.")

# summary across runs (if multiple)
if runs > 1:
    st.subheader(f"📊 Summary across {runs} runs")
    buys = sum(1 for r in all_results if r["human_position"] > 0)
    avg_sell_price = np.mean([r["human_avg_price"] for r in all_results if r["human_avg_price"] is not None]) if buys > 0 else None
    st.write(f"- Manipulation resulting in a human trade occurred in **{buys} / {runs}** runs.")
    if avg_sell_price is not None:
        st.write(f"- Average algo sell price when it filled the human: **₹{avg_sell_price:.2f}**")

# -------------------------------
# Download Option (first run)
# -------------------------------
csv = df.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download Simulation Log (CSV for first run)", csv, "simulation_log_run1.csv", "text/csv")

st.markdown("---")
st.markdown("🧠 *Educational use only — demonstrates illiquid option manipulation by algorithms.*")
