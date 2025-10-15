import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";

export default function App() {
  const backendURL = "http://127.0.0.1:55809";

  const [nodes, setNodes] = useState([]);
  const [compareData, setCompareData] = useState(null);
  const [form, setForm] = useState({
    node: "",
    area: "",
    solar: "",
    wind: "",
    battery: "",
    load: "",
  });
  const [message, setMessage] = useState("");

  // === Fetch nodes initially ===
  const fetchNodes = async () => {
    try {
      const res = await fetch(`${backendURL}/nodes`);
      const json = await res.json();
      setNodes(json);
    } catch (err) {
      console.error(" Failed to fetch nodes:", err);
    }
  };

  useEffect(() => {
    fetchNodes();
  }, []);

  // === Handle form input ===
  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  // === Add Node ===
  const handleAddNode = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch(`${backendURL}/add_node`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      const json = await res.json();
      setMessage(json.message || "Node added successfully");
      setForm({ node: "", area: "", solar: "", wind: "", battery: "", load: "" });
      fetchNodes();
    } catch (err) {
      setMessage(" Error adding node");
    }
  };

  // === Run Comparison ===
  const handleCompare = async () => {
    try {
      const res = await fetch(`${backendURL}/compare`);
      const json = await res.json();
      setCompareData(json);
      setMessage(" Comparison successful!");
    } catch (err) {
      console.error("Comparison error:", err);
      setMessage(" Failed to run comparison");
    }
  };

  return (
    <div className="container mt-5">
      <h1 className="text-center text-success mb-4">
        🌿 AI-Driven Renewable Energy Scheduler Dashboard
      </h1>

      {/* === Add Datacenter Form === */}
      <div className="card shadow mb-5">
        <div className="card-header bg-success text-white fw-bold">
          🏭 Add Datacenter Details
        </div>
        <div className="card-body">
          <form className="row g-3" onSubmit={handleAddNode}>
            {["node", "area", "solar", "wind", "battery", "load"].map((field, i) => (
              <div className="col-md-4" key={i}>
                <label className="form-label text-capitalize">{field}</label>
                <input
                  type={["solar", "wind", "battery", "load"].includes(field) ? "number" : "text"}
                  className="form-control"
                  name={field}
                  value={form[field]}
                  onChange={handleChange}
                  required
                />
              </div>
            ))}
            <div className="col-12">
              <button type="submit" className="btn btn-success">
                ➕ Add Datacenter
              </button>
            </div>
          </form>
        </div>
      </div>

      {message && <div className="alert alert-info text-center">{message}</div>}

      {/* === Node Table === */}
      <div className="card shadow mb-4">
        <div className="card-header bg-secondary text-white fw-bold">
          📋 Current Datacenters
        </div>
        <div className="card-body">
          {nodes.length === 0 ? (
            <p className="text-center text-muted">No datacenters added yet</p>
          ) : (
            <table className="table table-bordered text-center">
              <thead>
                <tr>
                  <th>Node</th>
                  <th>Area</th>
                  <th>Solar (W)</th>
                  <th>Wind (W)</th>
                  <th>Battery (%)</th>
                  <th>Load (W)</th>
                </tr>
              </thead>
              <tbody>
                {nodes.map((n, i) => (
                  <tr key={i}>
                    <td>{n.node}</td>
                    <td>{n.area}</td>
                    <td>{n.solar}</td>
                    <td>{n.wind}</td>
                    <td>{n.battery}</td>
                    <td>{n.load}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* === Run Comparison Button === */}
      <div className="text-center mb-4">
        <button className="btn btn-primary btn-lg" onClick={handleCompare}>
          🚀 Run Energy Optimization Comparison
        </button>
      </div>

      {/* === Comparison Results === */}
      {compareData && (
        <>
          <div className="row">
            <div className="col-md-6">
              <div className="card shadow mb-4">
                <div className="card-header bg-warning fw-bold">
                  ⚡ Greedy Optimization Results
                </div>
                <div className="card-body">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={compareData.greedy}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="node" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="solar" fill="#ffcc00" name="Solar (W)" />
                      <Bar dataKey="wind" fill="#00bcd4" name="Wind (W)" />
                      <Bar dataKey="assigned" fill="#f44336" name="Assigned (W)" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            <div className="col-md-6">
              <div className="card shadow mb-4">
                <div className="card-header bg-success text-white fw-bold">
                  🤖 NSGA-II Inspired AI Scheduler Results
                </div>
                <div className="card-body">
                  <ResponsiveContainer width="100%" height={300}>
                    <BarChart data={compareData.nsga}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="node" />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="solar" fill="#ffcc00" name="Solar (W)" />
                      <Bar dataKey="wind" fill="#00bcd4" name="Wind (W)" />
                      <Bar dataKey="assigned_ai" fill="#4caf50" name="AI Assigned (W)" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>

          {/* === Summary and Recommendation === */}
          <div className="card shadow mb-4">
            <div className="card-header bg-info text-white fw-bold">
              📊 Optimization Summary & Recommendation
            </div>
            <div className="card-body">
              <pre style={{ whiteSpace: "pre-wrap" }}>
                {compareData.explanation}
              </pre>
            </div>
          </div>
        </>
      )}

      {/* === Footer === */}
      <footer className="text-center text-muted mt-5">
        <small>
          Built for sustainable cloud computing research — comparing Greedy vs NSGA-II energy schedulers 🌞💨🔋
        </small>
      </footer>
    </div>
  );
}
