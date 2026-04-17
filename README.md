  
```markdown
# 🏎️ F1 Race Replay

**Real-Time Formula 1 Telemetry Visualization & Analytics Platform**

An interactive Formula 1 race visualization and data analysis tool built with Python! Experience real F1 races with live telemetry, track positions, and driver stats—all rendered in real-time at 60 FPS.

![F1 Race Replay Screenshot](https://kimi-web-img.moonshot.cn/prod-data/online-image/search-upload/1dddee9918d692eb9b79d56438f82c4a)

---

## ✨ Features

### 🏁 Core Functionality

- **Real Race Data**: Load actual F1 telemetry from 2018-2024 seasons using FastF1
- **Interactive Track Map**: Watch 20+ cars move on accurate circuit layouts
- **Live Telemetry**: Speed, gear, throttle percentage, brake status, and DRS activation
- **Dynamic Leaderboard**: Real-time race positions with official team colors
- **Weather Integration**: Track temperature, air temperature, humidity, and wind speed

### 🎮 Playback Controls

- ⏯️ **Play/Pause**: Spacebar or on-screen button
- ⚡ **Variable Speed**: 0.5x, 1.0x, 2.0x, 4.0x playback speeds
- ⏮️ **Time Seeking**: Arrow keys to jump ±10 seconds
- 📊 **Progress Bar**: Visual race progress indicator

### 🎨 Visual Design

- **Team-Colored Cars**: Authentic F1 team colors (Ferrari red, Mercedes teal, Red Bull blue, etc.)
- **Glow Effects**: Cars emit team-colored halos for visibility
- **Dark Theme**: Professional racing-inspired UI with high contrast
- **Responsive Layout**: Adaptive panels for telemetry, leaderboard, and controls

---

## 🛠️ Tech Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Language** | Python 3.8+ | Core application logic |
| **Game Engine** | Arcade | 2D graphics rendering & game loop |
| **F1 Data API** | FastF1 | Official F1 telemetry & timing data |
| **Data Processing** | Pandas | Time-series data manipulation |
| **Numerical Computing** | NumPy | Coordinate transformations & math |
| **Multithreading** | Python threading | Non-blocking data loading |

---

## 📦 Installation

### Prerequisites

- Python 3.8 or higher
- Internet connection (for downloading F1 data from Ergast API)
- 2GB RAM minimum (4GB recommended)

### Step 1: Clone Repository

```bash
git clone https://github.com/devikiran-04/F1-Race-Replay.git
cd F1-Race-Replay
```

### Step 2: Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
pip install arcade fastf1 pandas numpy
```

### Step 4: Run the Application

```bash
python main_simple.py
```

---

## 🎮 Usage Guide

### Main Menu

1. **Select Season**: Click `< >` to choose year (2018-2024)
2. **Select Grand Prix**: Click `< GP GP >` to choose circuit
3. **Load Race**: Click `LOAD RACE` to download and process data

### Race Replay Controls

| Control | Action |
|---------|--------|
| `SPACE` | Play / Pause |
| `←` Left Arrow | Seek backward 10 seconds |
| `→` Right Arrow | Seek forward 10 seconds |
| `R` | Reset to race start |
| Mouse Click | Interactive buttons |

### Screen Layout

```
┌─────────────────────────────────────────────────────────────┐
│  Monaco 2023 - Race Replay          01:23:456               │
├──────────┬──────────────────────────────┬──────────────────┤
│          │                              │                  │
│  LIVE    │                              │   LEADERBOARD    │
│TELEMETRY │      TRACK VISUALIZATION     │   P1 VER         │
│  P1      │                              │   P2 PER         │
│  Speed:  │     [Cars moving on track]   │   P3 HAM         │
│  285 km/h│                              │   ...            │
│  Gear: 7 │                              │                  │
│Throttle: │                              │   P20            │
│  ████████│                              │                  │
│  DRS: ON │                              │                  │
│          │                              │                  │
├──────────┴──────────────────────────────┴──────────────────┤
│  [PLAY]  [2.0x]  ████████████████████░░░░░░░░░░  Progress  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🏗️ Architecture

### Data Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  FastF1 API │───▶│  Pandas DF  │───▶│  Coordinate │
│  (Ergast)   │    │  Processing │    │  Transform  │
└─────────────┘    └─────────────┘    └──────┬──────┘
                                             │
┌─────────────┐    ┌─────────────┐    ┌──────▼──────┐
│   Arcade    │◀───│  Render at  │◀───│  Real-time  │
│   Display   │    │   60 FPS    │    │   Update    │
└─────────────┘    └─────────────┘    └─────────────┘
```

### Key Classes

| Class | Responsibility |
|-------|---------------|
| `F1RaceReplay` | Main application window, game loop |
| `CarData` | Dataclass for driver telemetry snapshot |
| `Button` | Interactive UI elements |
| `F1DataManager` | (Future) Data loading & caching |

---

## 🎨 Team Colors Reference

| Team | Drivers | Color Code | Hex |
|------|---------|------------|-----|
| **Red Bull Racing** | Verstappen, Pérez | 🔵 Blue | `#1E5BC6` |
| **Mercedes-AMG** | Hamilton, Russell | 🩵 Teal | `#00D2BE` |
| **Ferrari** | Leclerc, Sainz | 🔴 Red | `#DC0000` |
| **McLaren** | Norris, Piastri | 🟠 Orange | `#FF8000` |
| **Aston Martin** | Alonso, Stroll | 🟢 Green | `#006F62` |
| **Alpine** | Gasly, Ocon | 🔵 Blue | `#003C9B` |
| **Williams** | Albon, Sargeant | 🔵 Navy | `#0032A0` |
| **RB (Visa Cash App)** | Tsunoda, Ricciardo | 🔵 Light Blue | `#64A4FF` |
| **Haas F1 Team** | Hülkenberg, Magnussen | ⚫ Gray | `#8C8C8C` |
| **Kick Sauber** | Bottas, Zhou | 🟢 Dark Green | `#009640` |

---

## 📁 Project Structure

```
f1-race-replay/
│
├── main_simple.py          # Main application entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
├── LICENSE                # MIT License
│
├── f1_cache/              # FastF1 data cache (auto-created)
│   ├── 2023/
│   │   ├── Monaco/
│   │   └── ...
│   └── ...
│
└── assets/                # Optional assets folder
    ├── screenshots/
    └── sounds/            # Future: engine sounds
```

---

## 🚀 Performance Highlights

- **50K+ Data Points** processed per race
- **60 FPS Rendering** for smooth visualization
- **Multithreaded Data Pipelines** for non-blocking performance
- **Live Telemetry Dashboards** with real-time updates

---

## 🛣️ Roadmap

- [ ] Audio engine sounds synchronized with telemetry
- [ ] Driver comparison mode
- [ ] Sector time analysis
- [ ] Tire strategy visualization
- [ ] Export race data to video

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [FastF1](https://github.com/theOehrly/Fast-F1) for providing the official F1 telemetry API
- [Arcade](https://api.arcade.academy/en/latest/) library for the 2D graphics engine
- Formula 1 and the Ergast API for the data source

---

## 📸 Screenshots

<div align="center">
  <img src="https://kimi-web-img.moonshot.cn/prod-data/online-image/search-upload/bc372ed1f5aef1eaaadaf89da8bdd8cc" width="400" />
  <img src="https://kimi-web-img.moonshot.cn/prod-data/online-image/search-upload/2892d39adaeb987bb641d0ecee7c567a" width="400" />
  <img src="https://kimi-web-img.moonshot.cn/prod-data/online-image/search-upload/b357aa51eb1cde0f36cd7bcf231ea493" width="400" />
</div>

---

**Built with ❤️ for F1 fans by [Devi Kiran](https://github.com/devikiran-04)**

⭐ Star this repo if you like it!
```
