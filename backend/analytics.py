import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

def clean_sales(rows):
    """Pandas preprocessing: remove duplicates, invalid rows and fill missing numeric values."""
    if not rows:
        return pd.DataFrame(columns=["sale_date", "quantity", "unit_price", "total"])
    df = pd.DataFrame([dict(r) for r in rows])
    df = df.drop_duplicates()
    for col in ["quantity", "unit_price", "total"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df[col] = df[col].fillna(0)
    df = df[(df["quantity"] >= 0) & (df["unit_price"] >= 0)]
    df["sale_date"] = pd.to_datetime(df["sale_date"], errors="coerce")
    df = df.dropna(subset=["sale_date"])
    return df.sort_values("sale_date")

def forecast_daily_sales(rows, horizon=30):
    df = clean_sales(rows)
    if df.empty:
        return {"values": [], "method": "No sales history", "message": "Add sales records to generate a forecast."}
    daily = df.groupby("sale_date")["quantity"].sum().asfreq("D", fill_value=0)
    values = daily.to_numpy(dtype=float)
    if len(values) < 14:
        base = float(np.mean(values[-min(7, len(values)):]))
        predictions = [round(max(0, base), 2)] * horizon
        method = "7-day moving average (limited history)"
    else:
        X, y = [], []
        for i in range(7, len(values)):
            X.append(values[i-7:i])
            y.append(values[i])
        model = RandomForestRegressor(n_estimators=120, random_state=42)
        model.fit(np.asarray(X), np.asarray(y))
        window = list(values[-7:])
        predictions = []
        for _ in range(horizon):
            p = max(0.0, float(model.predict(np.asarray(window).reshape(1, -1))[0]))
            predictions.append(round(p, 2))
            window = window[1:] + [p]
        method = "Random Forest regression on historical daily sales"
    return {"values": predictions, "method": method,
            "message": "Forecast is an estimate based on recorded sales, not a guaranteed result."}

def inventory_status(stock, avg_daily_sales, lead_days=3, safety=2):
    reorder_level = max(0, avg_daily_sales) * max(0, lead_days) + max(0, safety)
    days_left = stock / avg_daily_sales if avg_daily_sales > 0 else None
    return {
        "reorder_level": round(reorder_level, 2),
        "days_left": round(days_left, 1) if days_left is not None else None,
        "needs_reorder": stock <= reorder_level
    }

def business_recommendations(products, sales, market_rows):
    suggestions = []
    sales_df = clean_sales(sales)
    market_df = pd.DataFrame([dict(x) for x in market_rows]) if market_rows else pd.DataFrame()
    for p in products:
        pid = p["id"]
        p_sales = sales_df[sales_df["product_id"] == pid] if not sales_df.empty and "product_id" in sales_df else pd.DataFrame()
        avg = float(p_sales["quantity"].mean()) if not p_sales.empty else 0
        stock = float(p["stock"])
        inv = inventory_status(stock, avg)
        if avg > 0 and inv["needs_reorder"]:
            suggestions.append(f"Inventory: {p['name']} may need restocking. Current stock is {stock:g}; estimated reorder level is {inv['reorder_level']:g}.")
        elif avg > 0 and stock > inv["reorder_level"] * 3:
            suggestions.append(f"Inventory: {p['name']} stock appears high compared with recorded sales. Review purchasing before reordering.")
        if p["unit_cost"] > 0 and p["selling_price"] > 0:
            margin = (p["selling_price"] - p["unit_cost"]) / p["unit_cost"] * 100
            if margin < 8:
                suggestions.append(f"Pricing: {p['name']} has a low markup ({margin:.1f}% over cost). Check expenses and local competitor prices.")
            elif p["competitor_price"] and p["selling_price"] > p["competitor_price"]:
                suggestions.append(f"Pricing: {p['name']} is priced above the competitor price you entered. Compare quality and customer value before changing it.")
        if not p_sales.empty and len(p_sales) >= 3:
            recent = p_sales.tail(3)["quantity"].mean()
            earlier = p_sales.head(max(1, len(p_sales)-3))["quantity"].mean()
            if recent > earlier * 1.2:
                suggestions.append(f"Demand: recorded sales of {p['name']} have recently increased. Monitor stock and customer feedback.")
            elif recent < earlier * 0.8:
                suggestions.append(f"Demand: recorded sales of {p['name']} have recently decreased. Ask customers about preferences and review pricing.")
    if not suggestions:
        suggestions.append("Start by recording products and daily sales. Agri Nexa will use those records to create business-specific suggestions.")
    if not market_df.empty:
        suggestions.append("Local market notes are available in your records. Review recent competitor prices and customer preferences before making a decision.")
    return suggestions
