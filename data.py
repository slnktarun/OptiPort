from flask import Flask, jsonify, request
import yfinance as yf
import numpy as np
from scipy.optimize import minimize
from flask_cors import CORS
import jwt
import datetime
from functools import wraps

app = Flask(__name__)
CORS(app)

# Secret key for JWT
app.config['SECRET_KEY'] = 'your_secret_key_here'  # change this to a strong secret

# Simple in-memory "user database"
USERS = {
    "user1": "password1",
    "user2": "password2"
}

# Authentication decorator
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        if 'Authorization' in request.headers:
            token = request.headers['Authorization'].split(" ")[1]
        if not token:
            return jsonify({"message": "Token is missing"}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])
            current_user = data['username']
        except:
            return jsonify({"message": "Token is invalid"}), 401
        return f(current_user, *args, **kwargs)
    return decorated

# Login route
@app.route("/api/login", methods=["POST"])
def login():
    auth = request.json
    if not auth or not auth.get('username') or not auth.get('password'):
        return jsonify({"message": "Missing username or password"}), 400

    username = auth['username']
    password = auth['password']

    if USERS.get(username) and USERS[username] == password:
        token = jwt.encode({
            'username': username,
            'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=2)
        }, app.config['SECRET_KEY'], algorithm="HS256")
        return jsonify({"token": token})
    else:
        return jsonify({"message": "Invalid credentials"}), 401

# Home route
@app.route("/")
def home():
    return jsonify({"message": "Portfolio API running"})

# Get current stock info
@app.route("/api/stock/<symbol>")
def get_stock(symbol):
    stock = yf.Ticker(symbol)
    info = stock.info

    if not info or "currentPrice" not in info:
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
        "fiftyTwoWeekLow": info.get("fiftyTwoWeekLow"),
    }
    return jsonify(data)

# Historical data
@app.route("/api/stock/<symbol>/history")
def history(symbol):
    period = request.args.get("period", "1y")
    interval = request.args.get("interval", "1d")

    df = yf.Ticker(symbol).history(period=period, interval=interval)
    if df.empty:
        return jsonify({"error": "No data available"}), 404

    df.reset_index(inplace=True)
    return jsonify(df.to_dict(orient="records"))

# Portfolio analysis (protected)
@app.route("/api/portfolio/analysis", methods=["POST"])
@token_required
def analyze(current_user):
    data_json = request.json
    portfolio = data_json.get("portfolio", {})

    if not portfolio:
        return jsonify({"error": "Portfolio cannot be empty"}), 400

    symbols = list(portfolio.keys())
    data = yf.download(symbols, period="1y", auto_adjust=True)["Close"].dropna()
    returns = data.pct_change().dropna()

    mean_returns = returns.mean()
    cov = returns.cov()

    latest_prices = data.iloc[-1]
    values = {s: latest_prices[s] * portfolio[s] for s in symbols}
    total_value = sum(values.values())

    weights = np.array([values[s] / total_value for s in symbols])

    port_return = np.dot(weights, mean_returns) * 252
    port_volatility = np.sqrt(weights.T @ (cov * 252) @ weights)
    sharpe = port_return / port_volatility if port_volatility else 0

    # Optimization functions
    def metrics(w):
        ret = np.dot(w, mean_returns) * 252
        vol = np.sqrt(w.T @ (cov * 252) @ w)
        return ret, vol

    def neg_sharpe(w, rf=0.02):
        ret, vol = metrics(w)
        return -(ret - rf) / vol

    constraints = {'type': 'eq', 'fun': lambda w: np.sum(w) - 1}
    bounds = tuple((0, 1) for _ in symbols)
    guess = np.ones(len(symbols)) / len(symbols)

    # Minimum variance portfolio
    min_var = minimize(lambda w: metrics(w)[1], guess, bounds=bounds, constraints=constraints)
    min_w = min_var.x
    min_r, min_v = metrics(min_w)

    # Maximum Sharpe ratio portfolio
    max_sharpe = minimize(neg_sharpe, guess, bounds=bounds, constraints=constraints)
    max_w = max_sharpe.x
    max_r, max_v = metrics(max_w)

    # Individual stock stats
    stock_stats = []
    for sym in symbols:
        stock_stats.append({
            "symbol": sym,
            "mean_return": float(mean_returns[sym] * 252),
            "volatility": float(returns[sym].std() * np.sqrt(252)),
            "weight_in_portfolio": float(weights[symbols.index(sym)]),
            "value": float(values[sym]),
        })

    response = {
        "portfolio_value": float(total_value),
        "portfolio_return": float(port_return),
        "portfolio_risk": float(port_volatility),
        "portfolio_sharpe_ratio": float(sharpe),
        "individual_stocks": stock_stats,
        "equal_weighted_portfolio": {s: round(1 / len(symbols), 3) for s in symbols},
        "minimum_variance_portfolio": {
            "weights": dict(zip(symbols, min_w.round(3).tolist())),
            "expected_return": float(min_r),
            "volatility": float(min_v),
        },
        "maximum_sharpe_portfolio": {
            "weights": dict(zip(symbols, max_w.round(3).tolist())),
            "expected_return": float(max_r),
            "volatility": float(max_v),
        }
    }

    return jsonify(response)


if __name__ == "__main__":
    app.run(debug=True)
