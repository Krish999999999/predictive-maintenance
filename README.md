# MachineGuard — AI Predictive Maintenance System

A full-stack web application for monitoring industrial machines using ESP32 sensor data (temperature & vibration), storing historical records, and providing predictive maintenance insights using the Google Gemini AI API.

## Project Structure

```text
predictive-maintenance/
├── backend/               # FastAPI Python Server
│   ├── main.py            # API & WebSocket endpoints
│   ├── database.py        # SQLite + SQLAlchemy operations
│   ├── serial_reader.py   # Reads data from ESP32
│   ├── demo_mode.py       # Generates fake data for testing
│   ├── ai_service.py      # Google Gemini API integration
│   └── alert_service.py   # State transitions & alerts
│
├── frontend/              # React + Vite Dashboard
│   ├── src/components/    # Reusable UI widgets
│   ├── src/pages/         # Dashboard, History, AI Analysis
│   └── src/services/      # API client & WebSocket hook
│
├── esp32/                 # Arduino Code
│   └── MachineGuard.ino   # Updated ESP32 sketch
│
└── .env                   # Configuration
```

---

## 1. Installation

### Requirements
- Python 3.10+
- Node.js 18+

### Setup Backend
```bash
cd backend
python -m venv venv
# On Windows: venv\Scripts\activate
# On Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### Setup Frontend
```bash
cd frontend
npm install
```

### Environment Configuration
Copy `.env.example` to `.env` in the root folder:
```bash
cp .env.example .env
```
Edit `.env` to match your setup:
- `SERIAL_PORT`: Your ESP32 COM port (e.g., `COM3`)
- `DEMO_MODE`: Set to `true` to test without an ESP32, or `false` to use real sensors.
- `AI_API_KEY`: Get a free key from Google AI Studio (https://aistudio.google.com/)

---

## 2. Running the Application

### Start Backend
Open a new terminal:
```bash
cd backend
# Make sure your virtual environment is activated if you created one
python main.py
```
*The backend runs at http://localhost:8000*

### Start Frontend
Open a new terminal:
```bash
cd frontend
npm run dev
```
*The frontend runs at http://localhost:5173*

---

## 3. ESP32 Configuration

### Uploading the Code
1. Open `esp32/MachineGuard.ino` in the Arduino IDE.
2. Select your ESP32 board and COM port.
3. Install required libraries: `DallasTemperature`, `OneWire`.
4. Upload the sketch.

### How the Data Works
The updated sketch prints both the human-readable format for your Serial Monitor and a structured JSON format required by the backend:
`DATA:{"temperature":32.8,"tempStatus":"NORMAL","vibration":0.123,"vibStatus":"NORMAL","health":95,"machineStatus":"EXCELLENT"}`

---

## 4. Demo Mode

If you don't have the physical ESP32 connected, you can still test the entire dashboard and AI system using Demo Mode.
1. Open `.env`
2. Set `DEMO_MODE=true`
3. Restart the backend.
The system will generate realistic sensor data with slow trends and occasional anomalies.

---

## 5. AI API Setup

To enable predictive analysis:
1. Go to [Google AI Studio](https://aistudio.google.com/) and create a free API key.
2. Open your `.env` file and set `AI_API_KEY=your_key_here`
3. Restart the backend.
4. On the dashboard, click "Analyze Now" in the AI Panel.

> **Security Note:** The API key is securely stored in the backend. It is never exposed to the frontend browser code.

---

## 6. Testing Checklist

- [ ] **Backend Starts**: `python main.py` connects to DB and serial (or demo).
- [ ] **Frontend Starts**: `npm run dev` opens the UI.
- [ ] **Dashboard Updates**: Sensor values change in real-time.
- [ ] **Charts Draw**: Lines appear on the temperature and vibration graphs.
- [ ] **History Logs**: Check the History page to see past readings.
- [ ] **AI Analysis**: Click "Analyze Now" to see a prediction (requires API key).
- [ ] **Demo Mode**: Verify data generates without an ESP32.

---

## Known Limitations (Prototype)

- **Vibration Calculation**: The current MPU6050 vibration calculation is a simple RMS magnitude approximation. In a true industrial setup, you would use high-frequency FFT analysis.
- **AI Constraints**: The AI is analyzing limited snapshot data. It is not a certified diagnostic tool and should not be used for actual industrial safety guarantees.
- **SQLite Database**: SQLite is great for prototypes, but for a production factory with thousands of readings per second, you would migrate to PostgreSQL or a time-series database like InfluxDB.
