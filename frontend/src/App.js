import React, { useState, useRef, useEffect } from "react";
import "./App.css";
import ProfileChart from "./ProfileChart";
import RegionalMap from "./RegionalMap";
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

  /* ---------- PROFILE DATA DETECTION ---------- */

  function isProfileData(text) {
    /**
     * Detect if response contains ARGO profile data
     * More strict: requires Float ID AND Temperature/Salinity vs Depth format
     * Prevents matching general ARGO explanations
     */
    if (!text || typeof text !== 'string') return false;
    
    // Must have explicit float ID format (not just the word in explanation)
    const hasFloatId = /Float ID:\s*\d+/.test(text);
    if (!hasFloatId) return false;
    
    // Must have depth measurements in the specific pattern: "0m: 28.5"
    const hasDepthMeasurements = /\d+m:\s*[\d.]+/.test(text);
    if (!hasDepthMeasurements) return false;
    
    // Must have "Location:" with coordinates pattern
    const hasLocation = /Location:\s*\([^)]+°[^)]+°\)/.test(text);
    if (!hasLocation) return false;
    
    return true;
  }

  function parseProfileData(text) {
    /**
     * Extract profile information from formatted text response
     * Handles responses like: "🌊 ARGO Temperature Profile - Atlantic\nFloat ID: 2901208..."
     */
    if (!text || typeof text !== 'string') return null;
    
    try {
      // Check if this looks like a profile response
      if (!text.includes('Float ID:') || !text.includes('Depth:')) return null;

      // Extract float ID
      const floatIdMatch = text.match(/Float ID:\s*(\d+)/);
      const float_id = floatIdMatch ? floatIdMatch[1] : "Unknown";

      // Extract location (latitude, longitude)
      const locationMatch = text.match(/Location:\s*\(([^,°]+)°,\s*([^°)]+)°\)/);
      const latitude = locationMatch ? parseFloat(locationMatch[1]) : 0;
      const longitude = locationMatch ? parseFloat(locationMatch[2]) : 0;

      // Extract timestamp
      const timestampMatch = text.match(/Timestamp:\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})/);
      const timestamp = timestampMatch ? timestampMatch[1] : new Date().toISOString().slice(0, 16).replace('T', ' ');

      // Extract region
      const regionMatch = text.match(/Profile - (\w+)/);
      const region = regionMatch ? regionMatch[1].toLowerCase() : "default";

      // Extract parameter type
      let parameter = "temperature";
      if (text.toLowerCase().includes("salinity")) parameter = "salinity";
      if (text.toLowerCase().includes("oxygen")) parameter = "oxygen";

      // Parse depth/value pairs from text
      // Format: "0m: 28.5°C" or "0m: 35.1 PSU" or "0m: 230 mmol/kg"
      const profileRegex = /(\d+)m:\s*([\d.]+)/g;
      const profile = [];
      let match;
      
      while ((match = profileRegex.exec(text)) !== null) {
        const depth = parseInt(match[1]);
        const value = parseFloat(match[2]);
        
        profile.push({
          depth: depth,
          [parameter]: value,
          temperature: parameter === "temperature" ? value : null,
          salinity: parameter === "salinity" ? value : null,
          oxygen: parameter === "oxygen" ? value : null,
          unit: parameter === "temperature" ? "°C" : parameter === "salinity" ? "PSU" : "mmol/kg"
        });
      }

      // Only return if we found profile data
      if (profile.length === 0) return null;

      // Calculate statistics
      const values = profile.map(p => p[parameter]).filter(v => v !== null);
      const source = text.match(/Source:\s*([^\n]+)/)?.[1] || "Unknown";

      return {
        float_id,
        latitude,
        longitude,
        timestamp,
        region,
        profile: profile,
        parameter,
        source,
        profile_type: parameter + "_vs_depth"
      };
    } catch (e) {
      console.error("Error parsing profile data:", e);
      return null;
    }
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

          // Check if message contains ARGO profile data
          const profileData = m.role === "bot" ? parseProfileData(m.text) : null;

          if (profileData) {
            const parameter = profileData.parameter || "temperature";
            
            return (
              <div key={i} className="bubble bot profile-viz">
                {/* Show formatted text response */}
                <div className="profile-text">
                  {m.text}
                </div>

                {/* Show profile chart if we have structured data */}
                {profileData.float_id && profileData.profile && (
                  <>
                    <ProfileChart profileData={profileData} parameter={parameter} />
                    <RegionalMap floatData={profileData} />
                  </>
                )}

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