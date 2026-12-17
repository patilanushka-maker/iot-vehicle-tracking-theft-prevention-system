# 01 — Project Overview

## What Is This Project?

The **IoT-Based Vehicle Tracking & Theft Prevention System** is a beginner-friendly Python software simulation that models how modern vehicle tracking platforms monitor a vehicle's location and detect suspicious activity.

Instead of connecting to a real car or physical GPS hardware, this project runs entirely on your computer using Python. It generates simulated GPS coordinates, checks whether the vehicle stays inside a safe area (a **geofence**), detects simulated theft events, saves records to CSV files, and displays everything on an interactive map dashboard.

---

## Simulation-First Approach

> **Important:** This is strictly a **software simulation**.
> - GPS readings, speed, and movement paths are generated in Python (`gps_simulator.py`).
> - Theft prevention is modeled as **software alerts and status flags** only.
> - There is **no** physical vehicle wiring, ignition cut-off, relay control, hardware microcontroller, database server, or cloud broker.

Why simulate first?
- **Safe & Accessible:** Anyone can run and test the entire system with just Python.
- **Reproducible:** You can replay normal trips, parked states, and geofence breaches on demand.
- **Clean Architecture:** Keeping the GPS source in its own module makes the codebase modular, testable, and easy to understand.

---

## Core Concepts Explained Simply

| Concept | Plain-Language Explanation |
| :--- | :--- |
| **GPS Telemetry** | Periodic location snapshots containing timestamp, latitude, longitude, and speed. |
| **Vehicle Monitor** | Keeps track of the vehicle's current state (for example, parked vs. moving) and recent locations. |
| **Geofence** | A virtual boundary (like a circle around a home or parking lot) used to check if the vehicle left its safe area. |
| **Theft Detection** | Simple, transparent software rules that raise an alert when suspicious activity happens (such as movement while locked/parked or exiting the geofence). |
| **CSV Storage** | Plain comma-separated text files stored in `data/` so you can inspect telemetry easily with Pandas or Excel. |
| **Interactive Dashboard** | A Streamlit web app with a Folium map to visualize the simulated vehicle route and alerts. |

---

## Planned Development Phases

1. **Phase 1 — Project Structure & Documentation (Completed)**
   - Create the `src/` package layout, empty placeholder modules, `requirements.txt`, `README.md`, and foundational technical documentation.
2. **Phase 2 — GPS Simulation & Vehicle Monitoring (Completed)**
   - Generate realistic synthetic GPS points around **Pune, Maharashtra** (`18.5204, 73.8567` by default, configurable area), speeds from `0` to `100 km/h`, and ISO 8601 UTC timestamps (`gps_simulator.py`).
   - Validate incoming GPS readings and classify vehicle movement as `PARKED` (`speed == 0`) or `MOVING` (`speed > 0`) inside a standardized reading dictionary (`vehicle_monitor.py`).
3. **Phase 3 — Vehicle Movement Tracking (Completed)**
   - Compare two consecutive GPS readings to compute Haversine distance travelled (`distance_km`), elapsed time (`elapsed_seconds`), and calculated average speed (`average_speed_kmh`).
4. **Phase 4 — Circular Geofencing (Completed)**
   - Define a virtual circular safe zone (`create_geofence`, defaulting to Pune with a configurable `2.0 km` radius) and check whether a vehicle's coordinates are `INSIDE` or `OUTSIDE` (`check_geofence`).
   - **Why configurable radius?** Different scenarios need different safe zones — e.g., `0.2 km` for a home parking lot, `2.0 km` for a neighborhood, or `15.0 km` for city-wide delivery routes.
5. **Phase 5 — Rule-Based Theft Detection (Completed)**
   - Implemented `theft_detector.py` (`evaluate_vehicle_security`) using transparent `if`-based rules instead of AI/ML black boxes.
   - **Arming vs. Disarming:** When `security_armed=True` (`ARMED`), the vehicle is expected to stay parked, so any `MOVING` reading raises `UNEXPECTED_MOVEMENT`. When `security_armed=False` (`DISARMED`), normal driving inside the safe zone is allowed without movement alerts.
   - **Geofence Exit Alerts:** Whenever the vehicle is `OUTSIDE` the configured geofence, a `GEOFENCE_EXIT` alert is raised regardless of whether security is armed or disarmed.
   - **Suspicious Activity ≠ Confirmed Theft:** A movement or boundary alert could be caused by authorized towing, a family member borrowing the car, or GPS drift — so alerts flag *suspicious activity* for human review, never confirmed theft.
   - **Local Simulation Only:** Alerts are plain Python dictionaries generated locally; no SMS, email, push notification, or real vehicle alarm/immobilizer is connected.
6. **Phase 6 — Local CSV Tracking History (Completed)**
   - **Why tracking history?** Keeping a chronological log lets you review past trips, verify when a geofence exit happened, and inspect alerts later instead of losing data when the program stops.
   - **Where is it stored?** By default in `data/vehicle_tracking_history.csv` on your own computer. It is **local storage only** and does not synchronize with any cloud service or database.
   - **How it works:** `save_tracking_record()` creates the file and header row automatically the first time, then appends each new 12-column record without overwriting earlier rows. `load_tracking_history()` reads all saved rows back as a list of dictionaries without changing the file.
7. **Phase 7 — Interactive Streamlit Dashboard (Completed)**
   - Launch locally from the project root with:
     ```powershell
     streamlit run src/vehicle_tracking/app.py
     ```
   - **Controls:** Choose `ARMED` (default) or `DISARMED` security mode and adjust the Pune geofence radius (`0.5–10.0 km`, default `2.0 km`).
   - **Generate Vehicle Update:** Clicking the button generates one simulated GPS reading, checks the geofence, evaluates security alerts, saves one 12-column row to `data/vehicle_tracking_history.csv`, and displays current metrics, alerts, and saved history (newest first).
   - **Reminder:** All GPS readings and security alerts are simulated locally in Python.
8. **Phase 8 — Interactive Folium Map & Route History (Completed)**
   - Added a **Vehicle Location Map & Route History** section to the Streamlit dashboard powered by `folium` and `streamlit-folium`.
   - **Vehicle Marker:** Shows the latest simulated vehicle location (green car pin when inside the geofence, red when outside) with a popup listing timestamp, coordinates, speed, movement, geofence, and security status.
   - **Geofence Circle:** Draws the configured circular safe zone as a dashed blue circle (converting `radius_km` to metres).
   - **Historical Locations & Route:** Plots up to the latest 500 valid historical readings (ignoring any malformed CSV rows without modifying the file), sorts them oldest-to-newest, and connects them with an orange route line once at least two valid readings exist (a line needs at least two points).
   - **Simulation Notice:** The map visualizes locally simulated GPS coordinates, not real vehicle locations.
9. **Phase 9 — CSV Download Feature (Completed)**
   - Added a **Download Vehicle Tracking History** section right below the tracking history table in the Streamlit dashboard.
   - Prepares the complete saved history (`data/vehicle_tracking_history.csv`) in memory as `vehicle_tracking_history.csv` (`text/csv`) with all 12 original columns in order — including every saved record, not just the latest 500 shown on the map.
   - If the CSV does not exist or contains no records, a helpful message is displayed instead of an empty download. The original CSV file is never modified or duplicated on disk.
10. **Phase 10 — Final Quality Audit & GitHub Readiness (Completed)**
    - Verified project structure, code safety, input validation, documentation accuracy, clean `.gitignore`, and full automated test + Streamlit health checks.

---

## Project Limitations

- **No physical GPS hardware** — coordinates and speeds are generated in Python.
- **No actual vehicle connection** — standalone local simulation only.
- **No real theft detection** — alerts indicate suspicious simulated activity, not confirmed theft.
- **No actual notifications** — no SMS, email, or push services are connected.
- **No ignition or immobilization control** — no relays or physical vehicle controls exist.
- **Local CSV storage only** — `data/vehicle_tracking_history.csv` does not sync with any database or cloud service.
- **Simulated coordinates and movement** — straight-line segments connect simulated points rather than real road trajectories.
