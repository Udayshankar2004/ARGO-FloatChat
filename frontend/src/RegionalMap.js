import React from "react";
import {
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from "recharts";
import "./RegionalMap.css";

/**
 * RegionalMap - Display ARGO float location on regional map
 * Shows latitude/longitude and float information
 */
function RegionalMap({ floatData }) {
  if (!floatData) {
    return <div className="map-error">No float location data available</div>;
  }

  const { float_id, region, latitude, longitude, profile } = floatData;

  // Create data point for the float
  const floatPoint = {
    lat: latitude,
    lon: longitude,
    name: float_id
  };

  // Regional boundaries for context
  const regionBounds = {
    atlantic: { latMin: 10, latMax: 40, lonMin: -70, lonMax: -10 },
    pacific: { latMin: -10, latMax: 30, lonMin: -160, lonMax: -100 },
    india: { latMin: -20, latMax: 20, lonMin: 40, lonMax: 100 },
    equatorial: { latMin: -10, latMax: 10, lonMin: -80, lonMax: 80 },
    default: { latMin: -30, latMax: 30, lonMin: -40, lonMax: 40 }
  };

  const bounds = regionBounds[region] || regionBounds.default;

  // Create grid points for background reference
  const gridData = [];
  for (let lat = Math.ceil(bounds.latMin / 10) * 10; lat <= bounds.latMax; lat += 10) {
    for (let lon = Math.ceil(bounds.lonMin / 10) * 10; lon <= bounds.lonMax; lon += 10) {
      gridData.push({
        lat: lat,
        lon: lon,
        type: "grid"
      });
    }
  }

  const data = [
    ...gridData,
    { ...floatPoint, type: "float" }
  ];

  // Calculate average temperature (for metadata display)
  const avgTemp = profile && profile.length > 0
    ? (profile.reduce((sum, p) => sum + (p.temperature || 0), 0) / profile.length).toFixed(1)
    : "N/A";

  return (
    <div className="regional-map-container">
      <div className="map-header">
        <h3>📍 ARGO Float Location - {region.charAt(0).toUpperCase() + region.slice(1)}</h3>
      </div>

      <div className="map-chart-wrapper">
        <ResponsiveContainer width="100%" height={300}>
          <ScatterChart
            margin={{ top: 20, right: 20, bottom: 60, left: 60 }}
            data={data}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e0e0e0" />
            <XAxis
              dataKey="lon"
              label={{ value: "Longitude (°)", position: "insideBottomRight", offset: -40 }}
              domain={[bounds.lonMin, bounds.lonMax]}
              type="number"
            />
            <YAxis
              dataKey="lat"
              label={{ value: "Latitude (°)", angle: -90, position: "insideLeft" }}
              domain={[bounds.latMin, bounds.latMax]}
              type="number"
            />
            <Tooltip
              cursor={{ strokeDasharray: "3 3" }}
              contentStyle={{
                backgroundColor: "#f3f4f6",
                border: "2px solid #4ECDC4",
                borderRadius: "8px"
              }}
              formatter={(value) => value.toFixed(2)}
              labelFormatter={(label) => `Loc: ${label}°`}
            />
            <Legend />

            {/* Grid reference points */}
            <Scatter
              name="Reference Grid"
              data={gridData}
              fill="#ddd"
              shape="diamond"
              isAnimationActive={false}
            />

            {/* Active float */}
            <Scatter
              name={`Float ${float_id}`}
              data={[floatPoint]}
              fill="#FF6B6B"
              shape="circle"
              isAnimationActive={true}
            />
          </ScatterChart>
        </ResponsiveContainer>
      </div>

      <div className="map-info-grid">
        <div className="info-card">
          <span className="info-label">Float ID</span>
          <span className="info-value">{float_id}</span>
        </div>
        <div className="info-card">
          <span className="info-label">Latitude</span>
          <span className="info-value">{latitude.toFixed(2)}°</span>
        </div>
        <div className="info-card">
          <span className="info-label">Longitude</span>
          <span className="info-value">{longitude.toFixed(2)}°</span>
        </div>
        <div className="info-card">
          <span className="info-label">Surface Temp</span>
          <span className="info-value">
            {profile && profile.length > 0
              ? `${profile[0].temperature || profile[0].salinity || profile[0].oxygen}°C`
              : "N/A"}
          </span>
        </div>
        <div className="info-card">
          <span className="info-label">Max Depth</span>
          <span className="info-value">
            {profile && profile.length > 0
              ? `${profile[profile.length - 1].depth}m`
              : "N/A"}
          </span>
        </div>
        <div className="info-card">
          <span className="info-label">Region</span>
          <span className="info-value">{region.charAt(0).toUpperCase() + region.slice(1)}</span>
        </div>
      </div>

      <div className="map-legend">
        <div className="legend-item">
          <span className="legend-dot" style={{ backgroundColor: "#FF6B6B" }}></span>
          <span>Active ARGO Float</span>
        </div>
        <div className="legend-item">
          <span className="legend-dot" style={{ backgroundColor: "#ddd" }}></span>
          <span>Reference Grid (10° spacing)</span>
        </div>
      </div>
    </div>
  );
}

export default RegionalMap;
