# Man Overboard Detection System

An experimental computer vision application for identifying potential man-overboard incidents using person detection, tracking, and configurable detection boundaries.

The application supports live webcam monitoring, prerecorded video analysis, and a built-in synthetic maritime simulation.

## Quick Start

### Requirements

- Windows 10 or 11
- Python 3.14.5, with pip and Tkinter
- Webcam or recorded video (optional)

The built-in simulation does not require a camera or external video files.

### Installation

Clone the repository or select **Code > Download ZIP** on GitHub and extract the files.

Open the project folder in VS Code and open a PowerShell terminal.

Create a virtual environment:

```powershell
python -m venv .venv
```

Install the required dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Launch the application:

```powershell
.\.venv\Scripts\python.exe main.py
```

The pretrained NanoDet model is included in the repository and does not require a separate download.

### Application Demonstration

[Download the demonstration video](https://github.com/LilliaParenteau/Man-Overboard-Detection-System/releases/latest/download/Man-Overboard-Detection-Demo.mp4)

[View the latest release](https://github.com/LilliaParenteau/Man-Overboard-Detection-System/releases/latest)

To experience the application without a webcam:

1. Launch the application.
2. Select **Start Demo**.
3. Observe the simulated individuals crossing the detection boundary.
4. Acknowledge the generated alerts.
5. Open **Incident History** to review the recorded events and associated screenshots.

The demonstration uses synthetic detections to exercise the tracking, boundary detection, alert handling, and incident recording functionality without relying on real camera footage or pretrained model inference.

## Features

- Real-time webcam monitoring
- Prerecorded video analysis
- Person detection using OpenCV and NanoDet
- Multi-person tracking with session-specific tracking IDs
- Configurable horizontal and vertical detection boundaries
- Direction-specific boundary crossing detection
- Visual and audible incident alerts
- Individual alert acknowledgment
- Cumulative session incident, screenshot, and logging counters
- SQLite incident history
- Optional camera and video incident screenshots
- Review of unlinked incident screenshots
- Built-in synthetic maritime simulation
- Background video processing
- Automated regression tests

## How It Works

1. OpenCV captures frames from a webcam or prerecorded video.
2. NanoDet identifies people within each frame.
3. A distance-based tracker associates detections across frames.
4. The boundary detector evaluates movement across the configured boundary.
5. A qualifying crossing generates a potential incident alert.
6. Incident details are recorded in a local SQLite database.
7. An incident screenshot is saved when screenshot recording is enabled.

The built-in demonstration supplies synthetic frames and detections instead of using the pretrained person detection model.

## Detection Boundary

The application supports horizontal and vertical boundaries with configurable crossing directions.

The default boundary is positioned horizontally at 50% of the frame, detecting downward crossings.

Users can adjust the boundary position, change its orientation, or reverse the detection direction.

A margin around the boundary helps reduce false crossing events caused by small position changes.

The demonstration uses a fixed boundary configuration to provide a repeatable simulation.

## Keyboard Controls

| Key | Action |
|---|---|
| A | Move boundary up or left |
| D | Move boundary down or right |
| R | Reverse detection direction |
| Q | Stop monitoring |

Boundary adjustments are disabled during the built-in demonstration.

## Monitoring Sessions

Each monitoring session receives a unique session identifier.

Tracking IDs identify temporary person tracks within a session and restart when a new session begins. Individual incident records retain unique database identifiers.

The application displays cumulative incident, screenshot, and database logging totals throughout each monitoring session.

Screenshot totals reflect requested and successfully saved screenshots. Logging totals reflect successfully recorded incidents relative to detected potential incidents.

These counters reset when a new monitoring session begins without removing previously recorded incident history.

## Incident History

Recorded incidents include:

- Unique incident ID
- UTC timestamp
- Session tracking ID
- Monitoring source
- Crossing direction
- Boundary position
- Detection confidence
- Session identifier
- Screenshot filename, when available

The incident history interface allows users to review previously recorded events and open associated screenshots.

Session identifiers distinguish incidents from separate monitoring sessions, even when temporary tracking IDs are repeated.

The application also allows users to review unlinked incident screenshots that may remain after a database write failure.

## Privacy and Local Storage

The application processes video locally and does not transmit footage to an external service.

Continuous video recording is not implemented.

Incident screenshot recording is disabled by default for webcams and prerecorded videos. Users may explicitly enable it when needed.

Synthetic demonstration screenshots are always saved.

Application data is stored under:

```text
%LOCALAPPDATA%\ManOverboardDetection\
```

The incident database is stored as `incidents.db`, with screenshots saved in the `incidents` subdirectory.

Incident history persists across application restarts and monitoring sessions.

To remove all locally stored incident records and screenshots, close the application and delete the ManOverboardDetection application data folder. The application will initialize new local storage when needed.

Local databases, recordings, incident evidence, and generated build files are excluded from the repository.

## Automated Testing

The project includes 125 automated tests covering:

- Person detection and coordinate conversion
- Person tracking
- Boundary crossing detection
- Incident database operations
- Screenshot handling and privacy controls
- Alert acknowledgment
- Monitoring sessions
- Cumulative screenshot and incident logging counters
- Session counter resets
- Video worker behavior
- Synthetic demonstration
- Error handling and recovery
- Incident history
- Application visuals

Run the test suite from the project directory:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

## Optional Local Windows Build

The application can also be packaged locally using PyInstaller.

Install the optional build dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
```

Run the included PowerShell build script:

```powershell
.\build_windows.ps1
```

The generated executable is located at:

```text
dist\ManOverboardDetection\ManOverboardDetection.exe
```

Keep the generated application directory intact when running the executable.

Compiled executables and bundled runtime dependencies are not distributed through this repository.

## Project Structure

| File | Purpose |
|---|---|
| main.py | Application interface and monitoring coordination |
| detector.py | NanoDet person detection integration |
| tracker.py | Person tracking |
| boundary.py | Directional boundary crossing detection |
| video_worker.py | Background video capture and processing |
| incidents.py | Incident screenshot storage |
| database.py | SQLite incident database |
| history.py | Incident history interface |
| demo.py | Synthetic maritime simulation |
| models/ | Pretrained model, inference helper, and license |
| test_*.py | Automated tests |
| requirements.txt | Runtime dependencies |
| requirements-build.txt | Optional build dependencies |
| build_windows.ps1 | Local Windows packaging script |
| THIRD_PARTY_NOTICES.md | Third-party attribution and licensing information |

## Technologies

- Python
- OpenCV
- NanoDet
- ONNX
- NumPy
- Tkinter
- SQLite
- unittest
- PyInstaller

## Physical Prototype Development

The current release represents the completed software phase of a larger hardware-integrated prototype. The physical prototype is in the planning and development phase, with the goal of integrating the existing detection software with low-cost embedded hardware.

The planned prototype consists of:

- Raspberry Pi Zero 2 W for system communication and embedded deployment experiments
- Arduino Nano for physical input and output control
- USB camera for live visual monitoring
- Servo motor for experimental camera positioning
- LED indicators and an audible buzzer for physical incident alerts
- Physical acknowledgment and reset buttons
- Serial communication between the detection software and embedded components

Initial hardware integration will use an existing computer for computer vision processing while the embedded components handle physical controls and alert outputs.

The hardware phase will explore embedded systems integration, hardware-software communication, physical alert mechanisms, and practical deployment considerations.

## Project Limitations

Person detection and tracking performance depend on camera placement, lighting, visibility, movement, and environmental conditions.

Occlusion, missed detections, tracking ID changes, and other computer vision limitations can produce missed incidents or false alerts.

A configured image boundary represents a virtual detection line, not a verified physical vessel boundary.

The synthetic demonstration validates application behavior under controlled conditions. It does not establish real-world maritime detection accuracy.

## Acknowledgments

The pretrained NanoDet model and associated inference helper are provided through OpenCV Zoo.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [models/README.md](models/README.md) for upstream sources, version information, and third-party licensing documentation.

## Project Scope

This independently developed application is intended for educational, experimental, and professional portfolio purposes.

It is not a certified maritime safety system and must not be relied upon as a substitute for human monitoring, emergency response procedures, or approved man-overboard detection equipment.