from flask import Flask, jsonify, request
import yfinance as yf
import pandas as pd
import numpy as np
from scipy.optimize import minimize

app = Flask(__name__)

# ✅ Route 1: Home
@app.route('/')
def home():
    return jsonify({"message": "Portfolio Development & Risk Analysis API is running!"})


# ✅ Route 2: Get current stock info
@app.route('/api/stock/<symbol>', methods=['GET'])
def get_stock_info(symbol):
    stock = yf.Ticker(symbol)
    info = stock.info
    if not info:
        return jsonify({"error": "Invalid stock symbol"}), 404

    data = {
        "symbol": symbol.upper(),
        "name": info.get("longName"),
        "sector": info.get("sector"),
        "currentPrice": info.get("currentPrice"),
        "marketCap": info.get("marketCap"),
        "currency": info.get("currency"),
        "previousClose": info.get("previousClose"),
        "fiftyTwoWeekHigh": info.get("fiftyTwoWeekHigh"),
        "fiftyTwoWeekLow": info.get("fiftyTwoWeekLow")
    }
    return jsonify(data)


# ✅ Route 3: Get historical data
@app.route('/api/stock/<symbol>/history', methods=['GET'])
def get_stock_history(symbol):
    period = request.args.get('period', '1y')  # default 1 year
    interval = request.args.get('interval', '1d')
    
    stock = yf.Ticker(symbol)
    hist = stock.history(period=period, interval=interval)

    if hist.empty:
        return jsonify({"error": "No data found"}), 404

    hist.reset_index(inplace=True)
    data = hist.to_dict(orient='records')
    return jsonify(data)


# ✅ Route 4: Portfolio analysis with risk and return
@app.route('/api/portfolio/analysis', methods=['POST'])
def portfolio_analysis():
    """
    Example input:
    {
        "portfolio": {
            "AAPL": 10,
            "MSFT": 5,
            "TSLA": 3
        }
    }
    """
    portfolio = request.json.get("portfolio", {})
    if not portfolio:
        return jsonify({"error": "Portfolio data required"}), 400

    # Step 1: Download historical data
    symbols = list(portfolio.keys())
    data = yf.download(symbols, period='1y', auto_adjust=True)['Close']

    data = data.dropna()

    # Step 2: Compute returns
    returns = data.pct_change().dropna()
    mean_returns = returns.mean()
    cov_matrix = returns.cov()

    # Step 3: Portfolio weights (based on quantity × price)
    latest_prices = data.iloc[-1]
    values = {symbol: latest_prices[symbol] * qty for symbol, qty in portfolio.items()}
    total_value = sum(values.values())
    weights = np.array([values[sym] / total_value for sym in symbols])

    # Step 4: Portfolio metrics
    port_return = np.dot(weights, mean_returns) * 252  # annualized
    port_volatility = np.sqrt(np.dot(weights.T, np.dot(cov_matrix * 252, weights)))
    sharpe_ratio = port_return / port_volatility if port_volatility > 0 else 0

    # Step 5: Optimize for min variance & max Sharpe
    def portfolio_metrics(weights):
        ret = np.dot(weights, mean_returns) * 252
        vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix * 252, weights)))
        return ret, vol

    def neg_sharpe(weights, risk_free_rate=0.02):
        ret, vol = portfolio_metrics(weights)
        return -(ret - risk_free_rate) / vol

    constraints = ({'type': 'eq', 'fun': lambda w: np.sum(w) - 1})
    bounds = tuple((0, 1) for _ in range(len(symbols)))
    init_guess = np.ones(len(symbols)) / len(symbols)

    # Minimum variance
    def portfolio_vol(weights):
        return portfolio_metrics(weights)[1]

    min_var_result = minimize(portfolio_vol, init_guess, method='SLSQP', bounds=bounds, constraints=constraints)
    min_var_weights = min_var_result.x
    min_ret, min_vol = portfolio_metrics(min_var_weights)

    # Maximum Sharpe ratio
    max_sharpe_result = minimize(neg_sharpe, init_guess, method='SLSQP', bounds=bounds, constraints=constraints)
    max_sharpe_weights = max_sharpe_result.x
    max_ret, max_vol = portfolio_metrics(max_sharpe_weights)



    # Step 6: Build JSON response
    stock_stats = []
    for sym in symbols:
        stock_stats.append({
            "symbol": sym,
            "mean_return": float(mean_returns[sym] * 252),
            "volatility": float(returns[sym].std() * np.sqrt(252)),
            "weight_in_portfolio": float(weights[symbols.index(sym)]),
            "value": float(values[sym])
        })

    response = {
        "portfolio_value": float(total_value),
        "portfolio_return": float(port_return),
        "portfolio_risk": float(port_volatility),
        "portfolio_sharpe_ratio": float(sharpe_ratio),
        "individual_stocks": stock_stats,
        "minimum_variance_portfolio": {
            "weights": dict(zip(symbols, min_var_weights.round(3).tolist())),
            "expected_return": float(min_ret),
            "volatility": float(min_vol)
        },
        "maximum_sharpe_portfolio": {
            "weights": dict(zip(symbols, max_sharpe_weights.round(3).tolist())),
            "expected_return": float(max_ret),
            "volatility": float(max_vol)
        }
    }

    return jsonify(response)


if __name__ == '__main__':
    app.run(debug=True)
