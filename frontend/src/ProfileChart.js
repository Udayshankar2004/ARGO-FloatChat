import React from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ScatterChart,
  Scatter
} from "recharts";
import "./ProfileChart.css";

/**
 * ProfileChart - Visualize ARGO depth profiles
 * Handles temperature, salinity, and oxygen profiles
 */
function ProfileChart({ profileData, parameter = "temperature" }) {
  if (!profileData || !profileData.profile) {
    return <div className="chart-error">No profile data available</div>;
  }

  const { float_id, region, latitude, longitude, timestamp, source, profile } = profileData;

  // Prepare data for chart
  const chartData = profile.map((point, idx) => ({
    depth: point.depth,
    value: point.temperature || point.salinity || point.oxygen,
    index: idx
  }));

  // Determine chart color and label based on parameter
  const getChartConfig = () => {
    switch (parameter) {
      case "temperature":
        return {
          color: "#FF6B6B",
          label: "Temperature (°C)",
          unit: "°C",
          yLabel: "Temperature"
        };
      case "salinity":
        return {
          color: "#4ECDC4",
          label: "Salinity (PSU)",
          unit: "PSU",
          yLabel: "Salinity"
        };
      case "oxygen":
        return {
          color: "#45B7D1",
          label: "Oxygen (mmol/kg)",
          unit: "mmol/kg",
          yLabel: "Dissolved Oxygen"
        };
      default:
        return {
          color: "#95E1D3",
          label: "Value",
          unit: "",
          yLabel: "Parameter"
        };
    }
  };

  const config = getChartConfig();

  // Calculate statistics
  const values = chartData.map(d => d.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const avg = (values.reduce((a, b) => a + b, 0) / values.length).toFixed(2);

  return (
    <div className="profile-chart-container">
      <div className="profile-header">
        <h3>
          🌊 {parameter.charAt(0).toUpperCase() + parameter.slice(1)} Profile
        </h3>
        <div className="profile-info">
          <span className="float-id">Float: {float_id}</span>
          <span className="region">{region}</span>
          <span className="timestamp">{timestamp}</span>
        </div>
      </div>

      <div className="profile-chart-wrapper">
        <ResponsiveContainer width="100%" height={400}>
          <LineChart
            data={chartData}
            margin={{ top: 5, right: 30, left: 0, bottom: 5 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
            <XAxis
              dataKey="value"
              label={{ value: config.label, position: "insideBottomRight", offset: -5 }}
              type="number"
              domain={['dataMin', 'dataMax']}
            />
            <YAxis
              reversed={true}
              label={{ value: "Depth (m)", angle: -90, position: "insideLeft" }}
              dataKey="depth"
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#f3f4f6",
                border: `2px solid ${config.color}`,
                borderRadius: "8px"
              }}
              formatter={(value) => `${value.toFixed(2)} ${config.unit}`}
              labelFormatter={(label) => `${label}m depth`}
            />
            <Legend />
            <Line
              type="monotone"
              dataKey="value"
              stroke={config.color}
              name={config.label}
              dot={{ fill: config.color, r: 4 }}
              activeDot={{ r: 6 }}
              strokeWidth={2}
              isAnimationActive={true}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="profile-stats">
        <div className="stat-box">
          <span className="stat-label">Max</span>
          <span className="stat-value">{max.toFixed(2)} {config.unit}</span>
        </div>
        <div className="stat-box">
          <span className="stat-label">Min</span>
          <span className="stat-value">{min.toFixed(2)} {config.unit}</span>
        </div>
        <div className="stat-box">
          <span className="stat-label">Average</span>
          <span className="stat-value">{avg} {config.unit}</span>
        </div>
        <div className="stat-box">
          <span className="stat-label">Levels</span>
          <span className="stat-value">{profile.length}</span>
        </div>
      </div>

      <div className="profile-location">
        <span className="location-label">📍 Location:</span>
        <span className="coords">{latitude.toFixed(2)}°, {longitude.toFixed(2)}°</span>
        <span className="source-label">Source: {source}</span>
      </div>
    </div>
  );
}

export default ProfileChart;
