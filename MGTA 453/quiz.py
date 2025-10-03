import pandas as pd
import numpy as np
import statsmodels.api as sm
import matplotlib.pyplot as plt

df = pd.read_parquet("prices.parquet")
# Price grid to test
price_grid = np.arange(df["price"].min(), df["price"].max() + 1)


def fit_logit_and_find_optimal(response_var):
    X = sm.add_constant(df["price"])
    y = df[response_var]
    model = sm.Logit(y, X).fit(disp=False)

    # Predict on price grid
    X_pred = sm.add_constant(price_grid)
    prob = model.predict(X_pred)
    revenue = price_grid * prob

    # Get optimal price and revenue
    optimal_idx = np.argmax(revenue)
    optimal_price = price_grid[optimal_idx]
    max_revenue = revenue[optimal_idx]

    # Plot (optional)
    plt.plot(price_grid, revenue)
    plt.xlabel("Price")
    plt.ylabel("Expected Revenue")
    plt.title(f"Optimal price for {response_var}")
    plt.show()

    return optimal_price, max_revenue


# Monday
opt_mon_price, max_rev_mon = fit_logit_and_find_optimal("mon_purchases")
print(f"Optimal Monday price: ${opt_mon_price} — Max revenue: ${max_rev_mon:.2f}")

# Tuesday
opt_tues_price, max_rev_tues = fit_logit_and_find_optimal("tues_purchases")
print(f"Optimal Tuesday price: ${opt_tues_price} — Max revenue: ${max_rev_tues:.2f}")

# Max willingness to pay Mike
print(f"Max willingness to pay Mike: ${max(max_rev_mon, max_rev_tues):.2f}")
