# SlotSense — Smart Parking Web App (Flask + YOLOv8)

A Flask web UI wrapped around the original **Car_Parking_Space_Detector_YOLOv8**
project. The detection logic itself (YOLOv8 inference, polygon occupancy test,
slot counting in `detection/utilis.py`) is **unchanged** from the original
`utilis.py` — this app only adds a browser front end.

## Pages

- **Home** — landing page explaining the project
- **Dashboard** — live detection video feed + Total / Available / Occupied slot cards
- **About** — how the detection pipeline works

## Project structure

```
smart_parking_webapp/
├── app.py                     # Flask routes (home, dashboard, about, video feed, stats API)
├── serial_bridge.py           # Forwards live stats to an Arduino over USB serial
├── requirements.txt
├── arduino/
│   └── slotsense_lcd/
│       └── slotsense_lcd.ino  # Arduino Uno sketch for a 16x2 I2C LCD
├── detection/
│   ├── utilis.py              # ORIGINAL detection functions, untouched
│   └── stream.py              # Wraps the original main.py loop for MJPEG streaming
├── models/
│   └── yolov8n.pt             # original model weights
├── data/
│   ├── Space_ROIs             # original pickled slot polygons (18 slots)
│   └── input_video/
│       └── parking_space.mp4  # original demo video
├── static/
│   ├── css/style.css
│   └── img/ROI_Reference.png
└── templates/
    ├── base.html
    ├── home.html
    ├── dashboard.html
    └── about.html
```

## Setup

```bash
cd smart_parking_webapp
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```bash
.\venv\Scripts\python.exe app.py
```

Then open **http://127.0.0.1:5000** in your browser and go to **Dashboard**
to see the live detection feed and slot counts.

## Arduino Uno LCD

The PC runs the Flask app and `serial_bridge.py`; the Uno receives the live
counts over its USB cable and updates a 16x2 I2C LCD. The LCD itself connects
to the Uno as follows:

| LCD I2C pin | Arduino Uno |
| --- | --- |
| VCC | 5V |
| GND | GND |
| SDA | A4 |
| SCL | A5 |

Install the **LiquidCrystal_I2C** library in the Arduino IDE, open
`arduino/slotsense_lcd/slotsense_lcd.ino`, and upload it to the Uno. The sketch
assumes LCD I2C address `0x27`; if the display stays blank, check the backpack
address and change `0x27` to `0x3F` if needed. Select the Uno's board and port
in the Arduino IDE, then close its Serial Monitor before starting the bridge.

Install the Python dependency if it is not already installed:

```powershell
.\venv\Scripts\python -m pip install pyserial
```

Keep the Flask app running, open `/dashboard` so its video feed is active, and
start the bridge in another PowerShell window. Replace `COM3` with the Uno's
port shown in the Arduino IDE:

```powershell
.\venv\Scripts\python.exe serial_bridge.py --port COM3
```

The bridge polls `/api/stats` and sends `total,occupied,available` over USB at
9600 baud. The LCD shows total slots on its first row and occupied/free slots
on its second row. Press `Ctrl+C` to stop the bridge.

## How the numbers get to the page

- `detection/stream.py` runs the same per-frame pipeline as the original
  `main.py` (YOLO detection → polygon occupancy test → draw overlays),
  but instead of `cv2.imshow()` it JPEG-encodes each frame and streams it
  to `/video_feed` as MJPEG, which the dashboard `<img>` tag consumes.
- After each frame, the live `total / occupied / available` counts are
  stored in memory and exposed at `/api/stats` (JSON), which the dashboard
  polls every 1.5s to update the three stat cards.
- The demo video loops automatically so the dashboard keeps running.
