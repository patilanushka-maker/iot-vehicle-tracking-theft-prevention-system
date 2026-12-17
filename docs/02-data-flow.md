# 02 — Data Flow

> **Current Status:** Phase 9 — Full local simulation pipeline, interactive Streamlit dashboard, Folium map/route history visualization, and in-memory CSV download are implemented.

## Active End-to-End Flow (Implemented in Phases 2–9)

```text
User clicks "Generate Vehicle Update" in Streamlit (app.py)
  (uses selected Security Mode [ARMED/DISARMED] + Geofence Radius [0.5–10.0 km])
          │
          ▼
gps_simulator.generate_gps_reading()          -> {timestamp, latitude, longitude, speed}
          │
          ▼
vehicle_monitor.process_gps_reading()         -> 5-field reading (+ movement_status)
          │
          ▼
geofence.create_geofence() & check_geofence() -> {geofence_status, distance_from_center_km, geofence_radius_km}
          │
          ▼
theft_detector.evaluate_vehicle_security()    -> {security_status, alert_status, alert_count, alerts}
          │
          ▼
app.build_tracking_record()                   -> 12-field CSV record dictionary
          │
          ▼
data_manager.save_tracking_record()           -> Appends 1 row to data/vehicle_tracking_history.csv
          │
          ▼
st.session_state["latest_update"]             -> Renders Current Status cards & Security Alerts
          │
          ▼
data_manager.load_tracking_history() (read-only)
  ├──► app.parse_valid_map_records() (oldest→newest, max 500, skips malformed rows)
  │      └──► app.build_vehicle_map() -> Folium Map (Geofence Circle + Route PolyLine + Markers) via st_folium
  ├──► app.prepare_history_dataframe() -> Renders Tracking History table (newest first)
  └──► data_manager.export_tracking_history_csv() (in-memory, ALL records, 12 columns)
         └──► st.download_button("vehicle_tracking_history.csv", mime="text/csv")
```

### Key Disclosures
- **Simulated Data Only:** GPS coordinates, map markers, routes, and alerts are generated locally in Python.
- **No Auto-Write on Load/Rerun:** Records are appended only when the user clicks **Generate Vehicle Update**; exporting CSV operates strictly in memory without modifying `data/vehicle_tracking_history.csv`.
- **Local Storage Only:** Tracking history lives at `data/vehicle_tracking_history.csv` without cloud sync.
