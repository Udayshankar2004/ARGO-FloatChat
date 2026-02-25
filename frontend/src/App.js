import React, { useState, useRef, useEffect } from "react";
import "./App.css";
import {
  Chart as ChartJS,
  LineElement,
  CategoryScale,
  LinearScale,
  PointElement,
  Tooltip,
  Legend
} from "chart.js";
import { Line } from "react-chartjs-2";

ChartJS.register(LineElement, CategoryScale, LinearScale, PointElement, Tooltip, Legend);

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [darkMode, setDarkMode] = useState(false);

  const chatEndRef = useRef(null);
  const fileRef = useRef(null);

  const sessionId = "web-session";

  const suggestions = [
    "Give numeric SST value",
    "Show SST trend last 7 days",
    "Detect SST anomaly",
    "Show min max SST"
  ];

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  function now() {
    return new Date().toLocaleTimeString();
  }

  /* ---------- REAL STREAMING ---------- */

  async function streamMessage(q) {
    setLoading(true);

    const res = await fetch("http://localhost:8000/api/chat-stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query: q,
        session_id: sessionId
      })
    });

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let text = "";

    setMessages(prev => [
      ...prev,
      { role: "bot", text: "", time: now() }
    ]);

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      text += decoder.decode(value);
      setMessages(prev => {
        const copy = [...prev];
        copy[copy.length - 1].text = text;
        return copy;
      });
    }

    setLoading(false);
  }

  /* ---------- SEND MESSAGE ---------- */

  async function sendMessage(q = input) {
    if (!q.trim()) return;

    setMessages(prev => [
      ...prev,
      { role: "user", text: q, time: now() }
    ]);

    setInput("");

    // If trend query → normal JSON call for chart
    if (q.toLowerCase().includes("trend")) {
      setLoading(true);

      const res = await fetch("http://localhost:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: q,
          session_id: sessionId
        })
      });

      const data = await res.json();

      if (Array.isArray(data.response)) {
        setMessages(prev => [
          ...prev,
          {
            role: "chart",
            data: data.response,
            time: now()
          }
        ]);
      } else {
        await streamMessage(q);
      }

      setLoading(false);
      return;
    }

    await streamMessage(q);
  }

  /* ---------- FILE UPLOAD ---------- */

  function handleFile(e) {
    const file = e.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = () => {
      const text = reader.result || "";
      sendMessage("Analyze this file:\n" + text.slice(0, 2000));
    };
    reader.readAsText(file);
  }

  /* ---------- RENDER ---------- */

  return (
    <div className={darkMode ? "app dark" : "app"}>

      <div className="header">
        🤖 FloatChat AI Ocean Assistant
        <button onClick={() => setDarkMode(!darkMode)}>
          {darkMode ? "☀ Light" : "🌙 Dark"}
        </button>
      </div>

      <div className="chat-area">

        {messages.map((m, i) => {

          if (m.role === "chart") {
            const labels = m.data.map(p => p.time);
            const values = m.data.map(p => p.value);

            const chartData = {
              labels,
              datasets: [{
                label: "SST (°C)",
                data: values,
                tension: 0.4
              }]
            };

            return (
              <div key={i} className="bubble bot-chart">
                <Line data={chartData} />
                <div className="time">{m.time}</div>
              </div>
            );
          }

          return (
            <div key={i} className={`bubble ${m.role}`}>
              {m.text}
              <div className="time">{m.time}</div>
            </div>
          );
        })}

        {loading && (
          <div className="bubble bot typing">
            Thinking...
          </div>
        )}

        <div ref={chatEndRef} />
      </div>

      <div className="chips">
        {suggestions.map(s => (
          <button key={s} onClick={() => sendMessage(s)}>
            {s}
          </button>
        ))}
      </div>

      <div className="input-bar">

        <button onClick={() => fileRef.current.click()}>
          📁
        </button>

        <input
          type="file"
          hidden
          ref={fileRef}
          onChange={handleFile}
        />

        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Ask anything about ocean data..."
        />

        <button onClick={() => sendMessage()}>
          ➤
        </button>

      </div>

    </div>
  );
}

export default App;