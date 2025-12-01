import { useState, useContext } from "react";
import axios from "axios";
import { AuthContext } from "../AuthContext";
import { useNavigate } from "react-router-dom";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const { login } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleLogin = async () => {
    try {
      const res = await axios.post("http://localhost:5000/api/login", {
        email,
        password,
      });

      login(res.data.token);
      navigate("/");
    } catch (err) {
      alert("Invalid login!");
    }
  };

  return (
    <div style={{ width: 300, margin: "auto", paddingTop: 80 }}>
      <h2>Login</h2>

      <input
        type="email"
        placeholder="Email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        style={{ width: "100%", padding: 10, marginBottom: 10 }}
      />

      <input
        type="password"
        placeholder="Password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        style={{ width: "100%", padding: 10 }}
      />

      <button
        onClick={handleLogin}
        style={{
          width: "100%",
          marginTop: 20,
          padding: 10,
          background: "green",
          color: "white",
        }}
      >
        Login
      </button>

      <p style={{ marginTop: 10 }}>
        No account? <a href="/signup">Signup</a>
      </p>
    </div>
  );
}
