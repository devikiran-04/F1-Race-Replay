# ui/main_window.py
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QPushButton, QLabel, 
                               QSlider, QComboBox, QSpinBox, 
                               QGroupBox, QGridLayout, QSplitter)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QColor, QPalette
import arcade
from threading import Thread
import time

from core.data_manager import F1DataManager
from graphics.track_renderer import TrackRenderer

class ArcadeWidget(QWidget):
    """Widget to embed Arcade window"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(800, 600)
        self.renderer = None
        
    def start_arcade(self):
        """Start Arcade in separate thread"""
        def run_arcade():
            self.renderer = TrackRenderer(1200, 800)
            arcade.run()
        
        self.thread = Thread(target=run_arcade, daemon=True)
        self.thread.start()

class MainWindow(QMainWindow):
    race_loaded = Signal(dict)
    frame_updated = Signal(list)
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("F1 Race Replay - Interactive Visualization")
        self.setMinimumSize(1400, 900)
        
        # Data management
        self.data_manager = F1DataManager()
        self.current_time = 0.0
        self.is_playing = False
        self.playback_speed = 1.0
        
        # Setup UI
        self._setup_ui()
        self._setup_styles()
        self._setup_timer()
        
        # Connect signals
        self.race_loaded.connect(self._on_race_loaded)
        self.frame_updated.connect(self._on_frame_updated)
        
    def _setup_styles(self):
        """Apply dark F1-themed stylesheet"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0a0a0f;
            }
            QWidget {
                background-color: #15151e;
                color: #ffffff;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QGroupBox {
                border: 2px solid #2a2a3a;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
                color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QPushButton {
                background-color: #e10600;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ff1500;
            }
            QPushButton:pressed {
                background-color: #b30500;
            }
            QPushButton:disabled {
                background-color: #444444;
                color: #888888;
            }
            QComboBox, QSpinBox {
                background-color: #1e1e2e;
                border: 1px solid #3a3a4a;
                padding: 5px;
                border-radius: 4px;
                color: white;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #1e1e2e;
                color: white;
                selection-background-color: #e10600;
            }
            QSlider::groove:horizontal {
                height: 8px;
                background: #2a2a3a;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #e10600;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
            QSlider::sub-page:horizontal {
                background: #e10600;
                border-radius: 4px;
            }
            QLabel {
                color: #cccccc;
            }
            QLabel#title {
                color: #ffffff;
                font-size: 24px;
                font-weight: bold;
            }
            QLabel#telemetry-value {
                color: #00ff88;
                font-size: 18px;
                font-weight: bold;
                font-family: 'Consolas', monospace;
            }
        """)
    
    def _setup_ui(self):
        """Create the user interface"""
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setSpacing(15)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Left panel - Controls
        left_panel = self._create_control_panel()
        layout.addWidget(left_panel, 1)
        
        # Center - Visualization
        center_panel = self._create_visualization_panel()
        layout.addWidget(center_panel, 4)
        
        # Right panel - Live Data
        right_panel = self._create_data_panel()
        layout.addWidget(right_panel, 1)
    
    def _create_control_panel(self):
        """Create left control panel"""
        panel = QGroupBox("Race Controls")
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Session Selection
        session_group = QGroupBox("Session Selection")
        session_layout = QGridLayout()
        
        session_layout.addWidget(QLabel("Year:"), 0, 0)
        self.year_spin = QSpinBox()
        self.year_spin.setRange(2018, 2024)
        self.year_spin.setValue(2023)
        session_layout.addWidget(self.year_spin, 0, 1)
        
        session_layout.addWidget(QLabel("Grand Prix:"), 1, 0)
        self.gp_combo = QComboBox()
        self.gp_combo.addItems([
            "Monaco", "Silverstone", "Monza", "Spa", 
            "Suzuka", "Austin", "Brazil", "Abu Dhabi"
        ])
        session_layout.addWidget(self.gp_combo, 1, 1)
        
        self.load_btn = QPushButton("Load Race Data")
        self.load_btn.clicked.connect(self._load_race)
        session_layout.addWidget(self.load_btn, 2, 0, 1, 2)
        
        session_group.setLayout(session_layout)
        layout.addWidget(session_group)
        
        # Playback Controls
        playback_group = QGroupBox("Playback")
        playback_layout = QVBoxLayout()
        
        # Play/Pause
        btn_layout = QHBoxLayout()
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.clicked.connect(self._toggle_playback)
        self.play_btn.setEnabled(False)
        btn_layout.addWidget(self.play_btn)
        
        self.reset_btn = QPushButton("⏮ Reset")
        self.reset_btn.clicked.connect(self._reset_playback)
        self.reset_btn.setEnabled(False)
        btn_layout.addWidget(self.reset_btn)
        
        playback_layout.addLayout(btn_layout)
        
        # Speed control
        playback_layout.addWidget(QLabel("Playback Speed:"))
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(25, 400)
        self.speed_slider.setValue(100)
        self.speed_slider.valueChanged.connect(self._update_speed)
        playback_layout.addWidget(self.speed_slider)
        
        self.speed_label = QLabel("1.0x")
        self.speed_label.setAlignment(Qt.AlignCenter)
        playback_layout.addWidget(self.speed_label)
        
        # Time slider
        playback_layout.addWidget(QLabel("Race Progress:"))
        self.time_slider = QSlider(Qt.Horizontal)
        self.time_slider.setRange(0, 1000)
        self.time_slider.valueChanged.connect(self._seek_time)
        playback_layout.addWidget(self.time_slider)
        
        self.time_label = QLabel("00:00:00")
        self.time_label.setAlignment(Qt.AlignCenter)
        playback_layout.addWidget(self.time_label)
        
        playback_group.setLayout(playback_layout)
        layout.addWidget(playback_group)
        
        # Driver Selection
        driver_group = QGroupBox("Focus Driver")
        driver_layout = QVBoxLayout()
        self.driver_combo = QComboBox()
        self.driver_combo.addItem("Leader (Auto)")
        driver_layout.addWidget(self.driver_combo)
        driver_group.setLayout(driver_layout)
        layout.addWidget(driver_group)
        
        layout.addStretch()
        panel.setLayout(layout)
        return panel
    
    def _create_visualization_panel(self):
        """Create center visualization panel"""
        panel = QGroupBox("Track Visualization")
        layout = QVBoxLayout()
        
        # Status bar
        self.status_label = QLabel("Ready to load race data")
        self.status_label.setStyleSheet("color: #888888; font-style: italic;")
        layout.addWidget(self.status_label)
        
        # Placeholder for Arcade view
        self.viz_container = QWidget()
        self.viz_container.setMinimumSize(1000, 700)
        self.viz_container.setStyleSheet("""
            background-color: #0a0a0f;
            border: 2px solid #2a2a3a;
            border-radius: 8px;
        """)
        layout.addWidget(self.viz_container)
        
        panel.setLayout(layout)
        return panel
    
    def _create_data_panel(self):
        """Create right data panel"""
        panel = QGroupBox("Live Telemetry")
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        # Create telemetry displays for top 3
        self.telemetry_displays = []
        for i in range(3):
            display = self._create_telemetry_card(i+1)
            layout.addWidget(display)
            self.telemetry_displays.append(display)
        
        # Weather info
        weather_group = QGroupBox("Conditions")
        weather_layout = QVBoxLayout()
        
        self.weather_labels = {
            'track': QLabel("Track: --°C"),
            'air': QLabel("Air: --°C"),
            'humidity': QLabel("Humidity: --%"),
            'wind': QLabel("Wind: -- m/s")
        }
        
        for label in self.weather_labels.values():
            weather_layout.addWidget(label)
        
        weather_group.setLayout(weather_layout)
        layout.addWidget(weather_group)
        
        layout.addStretch()
        panel.setLayout(layout)
        return panel
    
    def _create_telemetry_card(self, position: int):
        """Create a driver telemetry card"""
        card = QGroupBox(f"P{position}")
        layout = QGridLayout()
        
        # Driver name
        name_label = QLabel("---")
        name_label.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 14px;")
        layout.addWidget(name_label, 0, 0, 1, 2)
        
        # Speed
        layout.addWidget(QLabel("Speed:"), 1, 0)
        speed_val = QLabel("0 km/h")
        speed_val.setObjectName("telemetry-value")
        layout.addWidget(speed_val, 1, 1)
        
        # Gear
        layout.addWidget(QLabel("Gear:"), 2, 0)
        gear_val = QLabel("N")
        gear_val.setObjectName("telemetry-value")
        layout.addWidget(gear_val, 2, 1)
        
        # Throttle
        layout.addWidget(QLabel("Throttle:"), 3, 0)
        throttle_val = QLabel("0%")
        throttle_val.setObjectName("telemetry-value")
        layout.addWidget(throttle_val, 3, 1)
        
        # DRS
        layout.addWidget(QLabel("DRS:"), 4, 0)
        drs_val = QLabel("CLOSED")
        drs_val.setStyleSheet("color: #666666;")
        layout.addWidget(drs_val, 4, 1)
        
        card.setLayout(layout)
        
        # Store references for updates
        card.widgets = {
            'name': name_label,
            'speed': speed_val,
            'gear': gear_val,
            'throttle': throttle_val,
            'drs': drs_val
        }
        
        return card
    
    def _setup_timer(self):
        """Setup update timer"""
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_frame)
        self.timer.start(33)  # ~30 FPS
    
    def _load_race(self):
        """Load race data from FastF1"""
        self.load_btn.setEnabled(False)
        self.status_label.setText("Loading race data...")
        self.status_label.setStyleSheet("color: #ffaa00;")
        
        year = self.year_spin.value()
        gp = self.gp_combo.currentText()
        
        try:
            self.data_manager.load_race(year, gp)
            info = self.data_manager.get_session_info()
            
            # Update driver list
            self.driver_combo.clear()
            self.driver_combo.addItem("Leader (Auto)")
            for driver in info['drivers']:
                self.driver_combo.addItem(driver)
            
            # Initialize track visualization
            self._init_visualization()
            
            self.race_loaded.emit(info)
            self.status_label.setText(f"Loaded: {info['name']} {year}")
            self.status_label.setStyleSheet("color: #00ff88;")
            
            self.play_btn.setEnabled(True)
            self.reset_btn.setEnabled(True)
            
        except Exception as e:
            self.status_label.setText(f"Error: {str(e)}")
            self.status_label.setStyleSheet("color: #ff4444;")
            self.load_btn.setEnabled(True)
    
    def _init_visualization(self):
        """Initialize the Arcade visualization"""
        # Get track points from first driver's telemetry
        if self.data_manager.telemetry_data:
            first_driver = list(self.data_manager.telemetry_data.keys())[0]
            telemetry = self.data_manager.telemetry_data[first_driver]
            points = telemetry[['X', 'Y']].values
            
            # Start Arcade (simplified - in real implementation, 
            # you'd embed the arcade window properly)
            self.arcade_widget = ArcadeWidget()
            # self.arcade_widget.start_arcade()
    
    def _toggle_playback(self):
        """Toggle play/pause"""
        self.is_playing = not self.is_playing
        self.play_btn.setText("⏸ Pause" if self.is_playing else "▶ Play")
    
    def _reset_playback(self):
        """Reset to start"""
        self.current_time = 0.0
        self.time_slider.setValue(0)
        self.is_playing = False
        self.play_btn.setText("▶ Play")
    
    def _update_speed(self):
        """Update playback speed"""
        self.playback_speed = self.speed_slider.value() / 100.0
        self.speed_label.setText(f"{self.playback_speed:.1f}x")
    
    def _seek_time(self, value):
        """Seek to specific time"""
        # Map slider 0-1000 to actual session time
        # This is simplified - you'd calculate actual session duration
        self.current_time = value / 10.0
    
    def _update_frame(self):
        """Update visualization frame"""
        if not self.is_playing or not self.data_manager.telemetry_data:
            return
        
        # Advance time
        delta = 0.033 * self.playback_speed  # 33ms per frame
        self.current_time += delta
        
        # Get frame data
        cars = self.data_manager.get_frame_data(self.current_time)
        self.frame_updated.emit(cars)
        
        # Update time display
        minutes = int(self.current_time // 60)
        seconds = int(self.current_time % 60)
        millis = int((self.current_time % 1) * 1000)
        self.time_label.setText(f"{minutes:02d}:{seconds:02d}:{millis:03d}")
        
        # Update slider (simplified)
        # self.time_slider.setValue(int(self.current_time * 10))
    
    def _on_race_loaded(self, info: dict):
        """Handle race loaded signal"""
        pass  # UI already updated in _load_race
    
    def _on_frame_updated(self, cars: list):
        """Handle frame update signal"""
        # Update telemetry cards
        for i, display in enumerate(self.telemetry_displays):
            if i < len(cars):
                car = cars[i]
                w = display.widgets
                
                # Update team color border
                from graphics.track_renderer import TEAM_COLORS
                color = TEAM_COLORS.get(car.driver_code, (200, 200, 200))
                hex_color = f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}"
                display.setStyleSheet(f"""
                    QGroupBox {{ 
                        border: 2px solid {hex_color}; 
                        border-radius: 8px;
                        margin-top: 10px;
                    }}
                """)
                
                w['name'].setText(f"{car.position}. {car.driver_code}")
                w['speed'].setText(f"{int(car.speed)} km/h")
                w['gear'].setText(str(car.gear))
                w['throttle'].setText(f"{int(car.throttle * 100)}%")
                
                drs_text = "OPEN" if car.drs else "CLOSED"
                drs_color = "#00ff88" if car.drs else "#666666"
                w['drs'].setText(drs_text)
                w['drs'].setStyleSheet(f"color: {drs_color}; font-weight: bold;")
        
        # Update weather
        if self.data_manager.weather_data:
            w = self.data_manager.weather_data
            self.weather_labels['track'].setText(f"Track: {w.track_temp:.1f}°C")
            self.weather_labels['air'].setText(f"Air: {w.air_temp:.1f}°C")
            self.weather_labels['humidity'].setText(f"Humidity: {w.humidity:.1f}%")
            self.weather_labels['wind'].setText(f"Wind: {w.wind_speed:.1f} m/s")