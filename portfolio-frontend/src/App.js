import React, { useState } from "react";
import axios from "axios";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

// Backend base URL
const API_BASE = "http://localhost:5000";

function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");
  const [portfolio, setPortfolio] = useState([{ symbol: "", quantity: "" }]);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const [loginForm, setLoginForm] = useState({ username: "", password: "" });
  const [loginError, setLoginError] = useState("");

  // ======= Authentication =======
  const handleLogin = async () => {
    if (!loginForm.username || !loginForm.password) {
      setLoginError("Enter username and password");
      return;
    }

    try {
      const res = await axios.post(`${API_BASE}/api/login`, loginForm); 
      const token = res.data.token;
      setToken(token);
      localStorage.setItem("token", token);
      setLoginError("");
    } catch (err) {
      console.error(err);
      setLoginError("Invalid credentials or backend not reachable");
    }
  };

  const handleLogout = () => {
    setToken("");
    localStorage.removeItem("token");
    setResult(null);
    setPortfolio([{ symbol: "", quantity: "" }]);
  };

  // ======= Portfolio management =======
  const addRow = () => setPortfolio([...portfolio, { symbol: "", quantity: "" }]);
  const removeRow = (index) => setPortfolio(portfolio.filter((_, i) => i !== index));
  const updateRow = (index, field, value) => {
    const newList = [...portfolio];
    newList[index][field] = value;
    setPortfolio(newList);
  };

  // ======= Analyze Portfolio =======
  const analyzePortfolio = async () => {
    const data = {};
    portfolio.forEach((p) => {
      if (p.symbol && p.quantity) data[p.symbol.toUpperCase().trim()] = Number(p.quantity);
    });

    if (!Object.keys(data).length) {
      alert("Add at least 1 stock");
      return;
    }

    setLoading(true);
    try {
      const res = await axios.post(
        `${API_BASE}/api/portfolio/analysis`,
        { portfolio: data },
        { headers: { Authorization: `Bearer ${token}` } } // Pass JWT token
      );
      setResult(res.data);
    } catch (err) {
      console.error(err);
      if (err.response && err.response.status === 401) {
        alert("Session expired. Please login again.");
        handleLogout();
      } else {
        alert("Backend not reachable or unauthorized");
      }
    }
    setLoading(false);
  };

  // ======= Login page =======
  if (!token) {
    return (
      <div style={{ padding: 50, maxWidth: 400, margin: "auto" }}>
        <h2>🔐 Login</h2>
        <input
          placeholder="Username"
          value={loginForm.username}
          onChange={(e) => {
            setLoginForm({ ...loginForm, username: e.target.value });
            setLoginError("");
          }}
          style={{ width: "100%", padding: 8, marginBottom: 10 }}
        />
        <input
          type="password"
          placeholder="Password"
          value={loginForm.password}
          onChange={(e) => {
            setLoginForm({ ...loginForm, password: e.target.value });
            setLoginError("");
          }}
          style={{ width: "100%", padding: 8, marginBottom: 10 }}
        />
        <button
          onClick={handleLogin}
          style={{ padding: 10, width: "100%", background: "blue", color: "white" }}
        >
          Login
        </button>
        {loginError && <p style={{ color: "red" }}>{loginError}</p>}
      </div>
    );
  }

  // ======= Portfolio Page =======
  return (
    <div style={{ padding: 30, maxWidth: 800, margin: "auto" }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 20 }}>
        <h2>📊 Portfolio Analysis Tool</h2>
        <button onClick={handleLogout} style={{ background: "red", color: "white", padding: 8 }}>Logout</button>
      </div>

      {/* Portfolio Inputs */}
      {portfolio.map((row, index) => (
        <div key={index} style={{ display: "flex", gap: 10, marginBottom: 10 }}>
          <input
            type="text"
            placeholder="Stock Symbol (AAPL)"
            value={row.symbol}
            onChange={(e) => updateRow(index, "symbol", e.target.value)}
            style={{ flex: 1, padding: 8 }}
          />
          <input
            type="number"
            placeholder="Quantity"
            value={row.quantity}
            onChange={(e) => updateRow(index, "quantity", e.target.value)}
            style={{ width: 120, padding: 8 }}
          />
          <button onClick={() => removeRow(index)} style={{ background: "red", color: "white" }}>X</button>
        </div>
      ))}

      <button onClick={addRow} style={{ padding: 10, marginBottom: 20, background: "#2255ff", color: "white" }}>
        + Add Stock
      </button>

      <button
        onClick={analyzePortfolio}
        disabled={!token || loading}
        style={{ padding: 12, background: "green", color: "white", width: "100%" }}
      >
        {loading ? "Analyzing..." : "Analyze Portfolio"}
      </button>

      {/* Results */}
      {result && (
        <div style={{ marginTop: 30 }}>
          <h3>📈 Portfolio Summary</h3>
          <p><b>Total Value:</b> ${result.portfolio_value.toFixed(2)}</p>
          <p><b>Annual Return:</b> {(result.portfolio_return * 100).toFixed(2)}%</p>
          <p><b>Risk (Volatility):</b> {(result.portfolio_risk * 100).toFixed(2)}%</p>
          <p><b>Sharpe Ratio:</b> {result.portfolio_sharpe_ratio.toFixed(2)}</p>

          {/* Individual Stock Table */}
          <h3>📌 Individual Stock Stats</h3>
          <table border="1" width="100%" cellPadding="10">
            <thead>
              <tr>
                <th>Symbol</th>
                <th>Return</th>
                <th>Volatility</th>
                <th>Weight</th>
                <th>Value</th>
              </tr>
            </thead>
            <tbody>
              {result.individual_stocks.map((s) => (
                <tr key={s.symbol}>
                  <td>{s.symbol}</td>
                  <td>{(s.mean_return * 100).toFixed(2)}%</td>
                  <td>{(s.volatility * 100).toFixed(2)}%</td>
                  <td>{(s.weight_in_portfolio * 100).toFixed(2)}%</td>
                  <td>${s.value.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {/* Bar Chart */}
          <h3 style={{ marginTop: 30 }}>📊 Stock Performance Chart</h3>
          <ResponsiveContainer width="100%" height={350}>
            <BarChart
              data={result.individual_stocks.map((s) => ({
                symbol: s.symbol,
                return: (s.mean_return * 100).toFixed(2),
                volatility: (s.volatility * 100).toFixed(2),
                weight: (s.weight_in_portfolio * 100).toFixed(2),
              }))}
            >
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="symbol" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="return" fill="#4CAF50" name="Annual Return (%)" />
              <Bar dataKey="volatility" fill="#FF9800" name="Volatility (%)" />
              <Bar dataKey="weight" fill="#2196F3" name="Weight (%)" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

export default App;
