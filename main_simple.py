# main_simple.py
import arcade
import fastf1
import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import List, Optional
import threading
import time
import os

# Enable FastF1 cache (create directory if it doesn't exist)
cache_dir = 'f1_cache'
if not os.path.exists(cache_dir):
    os.makedirs(cache_dir)
fastf1.Cache.enable_cache(cache_dir)

# Color scheme
COLORS = {
    'background': (10, 10, 15),
    'track': (40, 40, 50),
    'track_line': (200, 200, 200),
    'text': (255, 255, 255),
    'panel_bg': (20, 20, 30, 230),
    'button': (225, 6, 0),  # F1 Red
    'button_hover': (255, 30, 30),
    'button_disabled': (60, 60, 70)
}

TEAM_COLORS = {
    'VER': (30, 91, 198), 'PER': (30, 91, 198),  # Red Bull
    'HAM': (0, 210, 190), 'RUS': (0, 210, 190),  # Mercedes
    'LEC': (220, 0, 0), 'SAI': (220, 0, 0),      # Ferrari
    'NOR': (255, 128, 0), 'PIA': (255, 128, 0),  # McLaren
    'ALO': (0, 111, 98), 'STR': (0, 111, 98),    # Aston Martin
    'GAS': (0, 60, 130), 'OCO': (0, 60, 130),    # Alpine
    'ALB': (0, 50, 120), 'SAR': (0, 50, 120),    # Williams
    'TSU': (100, 170, 255), 'RIC': (100, 170, 255), # RB/Visa Cash App
    'HUL': (140, 140, 140), 'MAG': (140, 140, 140), # Haas
    'BOT': (0, 150, 100), 'ZHO': (0, 150, 100),   # Kick Sauber
}

@dataclass
class CarData:
    driver_code: str
    position: int
    x: float
    y: float
    speed: float
    throttle: float
    brake: bool
    gear: int
    drs: bool

class Button:
    def __init__(self, x, y, width, height, text, callback, enabled=True):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.text = text
        self.callback = callback
        self.enabled = enabled
        self.hovered = False
    
    def draw(self):
        color = COLORS['button_hover'] if self.hovered and self.enabled else (COLORS['button'] if self.enabled else COLORS['button_disabled'])
        arcade.draw_lrbt_rectangle_filled(
            self.x - self.width/2, self.x + self.width/2,
            self.y - self.height/2, self.y + self.height/2,
            color
        )
        arcade.draw_text(self.text, self.x, self.y, 
                        (255, 255, 255), 12, 
                        anchor_x="center", anchor_y="center",
                        bold=True)
    
    def check_click(self, x, y):
        if not self.enabled:
            return False
        if (self.x - self.width/2 <= x <= self.x + self.width/2 and
            self.y - self.height/2 <= y <= self.y + self.height/2):
            self.callback()
            return True
        return False
    
    def check_hover(self, x, y):
        self.hovered = (self.x - self.width/2 <= x <= self.x + self.width/2 and
                       self.y - self.height/2 <= y <= self.y + self.height/2)

class F1RaceReplay(arcade.Window):
    def __init__(self, width=1400, height=900):
        super().__init__(width, height, "F1 Race Replay - Interactive Visualization", resizable=True)
        arcade.set_background_color(COLORS['background'])
        
        # Data management
        self.session = None
        self.telemetry_data = {}
        self.track_points = []
        self.cars: List[CarData] = []
        self.weather_data = None
        
        # Playback state
        self.is_playing = False
        self.current_time = 0.0
        self.playback_speed = 1.0
        self.max_time = 0.0
        
        # UI State
        self.ui_state = "menu"  # menu, loading, racing
        self.loading_progress = 0
        self.loading_text = ""
        self.selected_year = 2023
        self.selected_gp = "Monaco"
        
        # Buttons
        self.buttons = []
        self._setup_menu_buttons()
        
        # Scale and offset for track
        self.track_scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        
        # Font
        self.font = "Arial"
        
        # Debug info
        self.debug_info = ""
    
    def _setup_menu_buttons(self):
        self.buttons = []
        center_x = self.width / 2
        center_y = self.height / 2
        
        # Year selection
        self.buttons.append(Button(center_x - 150, center_y + 120, 60, 40, "<", lambda: self._change_year(-1)))
        self.buttons.append(Button(center_x + 150, center_y + 120, 60, 40, ">", lambda: self._change_year(1)))
        
        # GP selection
        self.gps = ["Bahrain", "Saudi Arabia", "Australia", "Azerbaijan", "Miami", 
                   "Monaco", "Spain", "Canada", "Austria", "UK", "Hungary", "Belgium",
                   "Netherlands", "Italy", "Singapore", "Japan", "Qatar", "USA", 
                   "Mexico", "Brazil", "Las Vegas", "Abu Dhabi"]
        self.gp_index = 5  # Monaco default
        
        self.buttons.append(Button(center_x - 150, center_y + 40, 80, 40, "< GP", lambda: self._change_gp(-1)))
        self.buttons.append(Button(center_x + 150, center_y + 40, 80, 40, "GP >", lambda: self._change_gp(1)))
        
        # Load button
        self.buttons.append(Button(center_x, center_y - 80, 200, 50, "LOAD RACE", self._start_load))
        
        # Playback buttons
        self.play_btn = Button(80, 50, 100, 40, "PLAY", self._toggle_playback, False)
        self.speed_btn = Button(200, 50, 80, 40, "1.0x", self._cycle_speed, False)
        self.buttons.extend([self.play_btn, self.speed_btn])
    
    def _change_year(self, delta):
        self.selected_year = max(2018, min(2024, self.selected_year + delta))
    
    def _change_gp(self, delta):
        self.gp_index = (self.gp_index + delta) % len(self.gps)
        self.selected_gp = self.gps[self.gp_index]
    
    def _start_load(self):
        self.ui_state = "loading"
        self.loading_text = "Connecting to FastF1..."
        self.telemetry_data = {}  # Clear previous data
        self.cars = []
        thread = threading.Thread(target=self._load_data)
        thread.start()
    
    def _load_data(self):
        try:
            self.loading_progress = 10
            self.loading_text = "Fetching session data..."
            
            self.session = fastf1.get_session(self.selected_year, self.selected_gp, 'R')
            self.loading_progress = 30
            self.loading_text = "Loading telemetry..."
            
            self.session.load()
            self.loading_progress = 60
            self.loading_text = "Processing drivers..."
            
            # Process telemetry - use position data from laps to get all drivers
            drivers = self.session.laps['Driver'].unique()
            print(f"Found {len(drivers)} drivers: {drivers}")
            
            for i, driver in enumerate(drivers):
                try:
                    laps = self.session.laps.pick_driver(driver)
                    if not laps.empty:
                        # Get the first lap for this driver to have continuous data
                        lap = laps.iloc[0]
                        tel = lap.get_telemetry()
                        if tel is not None and not tel.empty:
                            # Ensure we have required columns
                            if 'X' in tel.columns and 'Y' in tel.columns and 'Time' in tel.columns:
                                tel['Time'] = tel['Time'].dt.total_seconds()
                                # Add Position column if not present
                                if 'Position' not in tel.columns:
                                    tel['Position'] = i + 1
                                self.telemetry_data[driver] = tel
                                print(f"Loaded {driver}: {len(tel)} points")
                except Exception as e:
                    print(f"Error loading {driver}: {e}")
                
                self.loading_progress = 60 + (i / len(drivers)) * 30
            
            print(f"Total drivers with telemetry: {len(self.telemetry_data)}")
            
            # Setup track
            if self.telemetry_data:
                first_driver = list(self.telemetry_data.keys())[0]
                telemetry = self.telemetry_data[first_driver]
                self._setup_track(telemetry[['X', 'Y']].values)
                self.max_time = max(t['Time'].max() for t in self.telemetry_data.values())
                print(f"Track setup complete. Max time: {self.max_time}")
            else:
                print("No telemetry data loaded!")
            
            # Get weather
            try:
                weather = self.session.weather_data
                if not weather.empty:
                    self.weather_data = {
                        'track': weather['TrackTemp'].mean(),
                        'air': weather['AirTemp'].mean(),
                        'humidity': weather['Humidity'].mean(),
                        'wind': weather['WindSpeed'].mean()
                    }
            except Exception as e:
                print(f"Weather error: {e}")
                self.weather_data = {'track': 35.0, 'air': 25.0, 'humidity': 50.0, 'wind': 5.0}
            
            self.loading_progress = 100
            time.sleep(0.5)
            self.ui_state = "racing"
            self.play_btn.enabled = True
            self.speed_btn.enabled = True
            self.is_playing = True  # Auto-start
            self.play_btn.text = "PAUSE"
            
        except Exception as e:
            self.loading_text = f"Error: {str(e)}"
            print(f"Loading error: {e}")
            time.sleep(2)
            self.ui_state = "menu"
    
    def _setup_track(self, points):
        if len(points) == 0:
            return
        
        x_coords = points[:, 0]
        y_coords = points[:, 1]
        
        center_x = (x_coords.max() + x_coords.min()) / 2
        center_y = (y_coords.max() + y_coords.min()) / 2
        
        width = x_coords.max() - x_coords.min()
        height = y_coords.max() - y_coords.min()
        
        padding = 250
        scale_x = (self.width - padding * 2) / width
        scale_y = (self.height - 150) / height
        self.track_scale = min(scale_x, scale_y) * 0.9
        
        self.offset_x = self.width / 2 - center_x * self.track_scale
        self.offset_y = self.height / 2 - center_y * self.track_scale - 50
        
        self.track_points = [(x * self.track_scale + self.offset_x, 
                             y * self.track_scale + self.offset_y) 
                            for x, y in points]
        
        print(f"Track scale: {self.track_scale}, Offset: ({self.offset_x}, {self.offset_y})")
    
    def _toggle_playback(self):
        self.is_playing = not self.is_playing
        self.play_btn.text = "PAUSE" if self.is_playing else "PLAY"
    
    def _cycle_speed(self):
        speeds = [0.5, 1.0, 2.0, 4.0]
        idx = speeds.index(self.playback_speed) if self.playback_speed in speeds else 0
        self.playback_speed = speeds[(idx + 1) % len(speeds)]
        self.speed_btn.text = f"{self.playback_speed}x"
    
    def transform_point(self, x, y):
        return (x * self.track_scale + self.offset_x, y * self.track_scale + self.offset_y)
    
    def on_draw(self):
        self.clear()
        
        if self.ui_state == "menu":
            self._draw_menu()
        elif self.ui_state == "loading":
            self._draw_loading()
        elif self.ui_state == "racing":
            self._draw_race()
        
        # Draw buttons
        for button in self.buttons:
            if (self.ui_state == "menu" and button.text not in ["PLAY", "PAUSE", "0.5x", "1.0x", "2.0x", "4.0x"]) or \
               (self.ui_state == "racing" and button.text in ["PLAY", "PAUSE", "0.5x", "1.0x", "2.0x", "4.0x"]):
                button.draw()
    
    def _draw_menu(self):
        arcade.draw_text("F1 RACE REPLAY", self.width/2, self.height/2 + 200,
                        (255, 255, 255), 48, anchor_x="center", 
                        font_name=self.font, bold=True)
        arcade.draw_text("Interactive Formula 1 Visualization", self.width/2, self.height/2 + 150,
                        (150, 150, 150), 20, anchor_x="center")
        
        arcade.draw_text(f"Year: {self.selected_year}", self.width/2, self.height/2 + 120,
                        (255, 255, 255), 24, anchor_x="center", bold=True)
        arcade.draw_text(f"Grand Prix: {self.selected_gp}", self.width/2, self.height/2 + 40,
                        (255, 255, 255), 24, anchor_x="center", bold=True)
        
        arcade.draw_text("Select a race and click LOAD RACE", self.width/2, self.height/2 - 150,
                        (100, 100, 100), 16, anchor_x="center")
    
    def _draw_loading(self):
        arcade.draw_text("LOADING RACE DATA", self.width/2, self.height/2 + 50,
                        (255, 255, 255), 36, anchor_x="center", bold=True)
        
        bar_width = 400
        bar_height = 30
        x = self.width/2 - bar_width/2
        y = self.height/2 - bar_height/2
        
        arcade.draw_lrbt_rectangle_filled(x, x + bar_width, y - bar_height/2, y + bar_height/2,
                                         (40, 40, 50))
        arcade.draw_lrbt_rectangle_filled(x, x + bar_width * self.loading_progress/100, 
                                         y - bar_height/2, y + bar_height/2,
                                         (225, 6, 0))
        arcade.draw_lrbt_rectangle_outline(x, x + bar_width, y - bar_height/2, y + bar_height/2,
                                          (200, 200, 200), 2)
        
        arcade.draw_text(self.loading_text, self.width/2, y - 40,
                        (200, 200, 200), 16, anchor_x="center")
        arcade.draw_text(f"{int(self.loading_progress)}%", self.width/2, y,
                        (255, 255, 255), 14, anchor_x="center", anchor_y="center")
    
    def _draw_race(self):
        # Draw track
        if len(self.track_points) > 1:
            for i in range(len(self.track_points) - 1):
                x1, y1 = self.track_points[i]
                x2, y2 = self.track_points[i + 1]
                arcade.draw_line(x1, y1, x2, y2, COLORS['track_line'], 14)
                arcade.draw_line(x1, y1, x2, y2, COLORS['track'], 10)
        
        # Draw cars - MAKE SURE THEY'RE VISIBLE
        if self.cars:
            for car in self.cars:
                screen_x, screen_y = self.transform_point(car.x, car.y)
                color = TEAM_COLORS.get(car.driver_code, (200, 200, 200))
                
                # Draw larger circles for visibility
                # Outer glow
                arcade.draw_circle_filled(screen_x, screen_y, 12, (*color, 150))
                # Main car body
                arcade.draw_circle_filled(screen_x, screen_y, 8, color)
                # White center
                arcade.draw_circle_filled(screen_x, screen_y, 4, (255, 255, 255))
                
                # Driver label
                arcade.draw_text(car.driver_code, screen_x + 15, screen_y + 15,
                               (255, 255, 255), 12, bold=True)
                
                # Debug: draw position number
                arcade.draw_text(str(car.position), screen_x - 4, screen_y - 4,
                               (0, 0, 0), 10, bold=True)
        else:
            # Debug message if no cars
            arcade.draw_text("NO CARS DATA", self.width/2, self.height/2,
                           (255, 0, 0), 24, anchor_x="center")
        
        # Debug info
        if self.debug_info:
            arcade.draw_text(self.debug_info, 10, 100, (255, 255, 0), 12)
        
        # Left panel - Telemetry
        self._draw_telemetry_panel()
        
        # Right panel - Leaderboard
        self._draw_leaderboard()
        
        # Top bar - Session info
        arcade.draw_lrbt_rectangle_filled(0, self.width, self.height - 60, self.height,
                                         (20, 20, 30, 240))
        arcade.draw_text(f"{self.selected_gp} {self.selected_year} - Race Replay",
                        20, self.height - 35,
                        (255, 255, 255), 20, bold=True)
        
        # Time display
        minutes = int(self.current_time // 60)
        seconds = int(self.current_time % 60)
        millis = int((self.current_time % 1) * 1000)
        time_str = f"{minutes:02d}:{seconds:02d}.{millis:03d}"
        arcade.draw_text(time_str, self.width - 200, self.height - 35,
                        (255, 255, 255), 24, bold=True)
        
        # Car count indicator
        arcade.draw_text(f"Cars: {len(self.cars)}", self.width - 200, self.height - 60,
                        (150, 150, 150), 12)
        
        # Progress bar at bottom
        if self.max_time > 0:
            progress = min(self.current_time / self.max_time, 1.0)
            arcade.draw_lrbt_rectangle_filled(300, self.width - 300, 55, 70,
                                             (50, 50, 60))
            arcade.draw_lrbt_rectangle_filled(300, 300 + (self.width - 600) * progress, 55, 70,
                                             (225, 6, 0))
    
    def _draw_telemetry_panel(self):
        arcade.draw_lrbt_rectangle_filled(10, 220, 100, self.height - 80,
                                         COLORS['panel_bg'])
        
        if not self.cars:
            arcade.draw_text("NO DATA", 20, self.height - 120, (255, 0, 0), 16, bold=True)
            return
        
        leader = self.cars[0]
        y = self.height - 120
        
        color = TEAM_COLORS.get(leader.driver_code, (255, 255, 255))
        arcade.draw_text(f"P{leader.position} {leader.driver_code}", 20, y,
                        color, 18, bold=True)
        
        items = [
            ("Speed", f"{int(leader.speed)} km/h"),
            ("Gear", str(leader.gear)),
            ("Throttle", f"{int(leader.throttle * 100)}%"),
            ("Brake", "ON" if leader.brake else "OFF"),
            ("DRS", "OPEN" if leader.drs else "CLOSED")
        ]
        
        y -= 40
        for label, value in items:
            arcade.draw_text(f"{label}:", 20, y, (150, 150, 150), 12)
            
            val_color = (255, 255, 255)
            if label == "DRS" and leader.drs:
                val_color = (0, 255, 100)
            elif label == "Brake" and leader.brake:
                val_color = (255, 50, 50)
            elif label == "Speed":
                ratio = min(leader.speed / 350, 1.0)
                val_color = (int(255 * ratio), int(255 * (1-ratio)), 50)
            
            arcade.draw_text(value, 100, y, val_color, 14, bold=True)
            y -= 30
        
        # Throttle bar
        y -= 10
        arcade.draw_lrbt_rectangle_filled(20, 200, y - 10, y, (50, 50, 50))
        arcade.draw_lrbt_rectangle_filled(20, 20 + int(180 * leader.throttle), y - 10, y,
                                         (0, 200, 100))
        
        # Weather
        if self.weather_data:
            y -= 50
            arcade.draw_text("WEATHER", 20, y, (255, 255, 255), 14, bold=True)
            y -= 25
            arcade.draw_text(f"Track: {self.weather_data['track']:.1f}°C", 20, y, (200, 200, 200), 11)
            y -= 20
            arcade.draw_text(f"Air: {self.weather_data['air']:.1f}°C", 20, y, (200, 200, 200), 11)
    
    def _draw_leaderboard(self):
        arcade.draw_lrbt_rectangle_filled(self.width - 210, self.width - 10, 
                                         100, self.height - 80,
                                         COLORS['panel_bg'])
        
        arcade.draw_text("LEADERBOARD", self.width - 200, self.height - 110,
                        (255, 255, 255), 16, bold=True)
        
        if not self.cars:
            arcade.draw_text("NO DATA", self.width - 200, self.height - 140, (255, 0, 0), 12)
            return
        
        y = self.height - 140
        for i, car in enumerate(self.cars[:20]):
            color = TEAM_COLORS.get(car.driver_code, (200, 200, 200))
            
            arcade.draw_text(f"{car.position}", self.width - 200, y, (255, 255, 255), 12)
            arcade.draw_text(car.driver_code, self.width - 170, y, color, 12, bold=True)
            
            gap_color = (100, 255, 100) if i == 0 else (150, 150, 150)
            arcade.draw_text("▬", self.width - 120, y, gap_color, 10)
            
            y -= 22
    
    def on_update(self, delta_time):
        if self.ui_state != "racing":
            return
        
        if not self.is_playing:
            return
        
        # Update time
        self.current_time += delta_time * self.playback_speed
        
        if self.current_time > self.max_time:
            self.current_time = 0
            self.is_playing = False
            self.play_btn.text = "PLAY"
        
        # Get frame data
        self.cars = []
        
        if not self.telemetry_data:
            return
        
        for driver, telemetry in self.telemetry_data.items():
            try:
                # Skip empty telemetry
                if telemetry.empty or 'Time' not in telemetry.columns:
                    continue
                
                # Find closest timestamp
                time_diff = (telemetry['Time'] - self.current_time).abs()
                idx = time_diff.idxmin()
                row = telemetry.loc[idx]
                
                # Extract values with defaults
                x_val = float(row.get('X', 0)) if pd.notna(row.get('X')) else 0
                y_val = float(row.get('Y', 0)) if pd.notna(row.get('Y')) else 0
                
                car = CarData(
                    driver_code=driver,
                    position=int(row.get('Position', 0)) if pd.notna(row.get('Position')) else 0,
                    x=x_val,
                    y=y_val,
                    speed=float(row.get('Speed', 0)) if pd.notna(row.get('Speed')) else 0,
                    throttle=float(row.get('Throttle', 0)) if pd.notna(row.get('Throttle')) else 0,
                    brake=bool(row.get('Brake', False)) if pd.notna(row.get('Brake')) else False,
                    gear=int(row.get('nGear', 0)) if pd.notna(row.get('nGear')) else 0,
                    drs=bool(row.get('DRS', False)) if pd.notna(row.get('DRS')) else False
                )
                self.cars.append(car)
                
            except Exception as e:
                print(f"Error processing {driver}: {e}")
                continue
        
        self.cars.sort(key=lambda x: x.position)
        
        # Debug info
        if self.cars:
            self.debug_info = f"Time: {self.current_time:.2f}, Cars: {len(self.cars)}"
        else:
            self.debug_info = "No cars loaded"
    
    def on_mouse_press(self, x, y, button, modifiers):
        for btn in self.buttons:
            if btn.check_click(x, y):
                return
    
    def on_mouse_motion(self, x, y, dx, dy):
        for btn in self.buttons:
            btn.check_hover(x, y)
    
    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE and self.ui_state == "racing":
            self._toggle_playback()
        elif key == arcade.key.LEFT and self.ui_state == "racing":
            self.current_time = max(0, self.current_time - 10)
        elif key == arcade.key.RIGHT and self.ui_state == "racing":
            self.current_time = min(self.max_time, self.current_time + 10)
        elif key == arcade.key.R and self.ui_state == "racing":
            self.current_time = 0

def main():
    app = F1RaceReplay()
    arcade.run()

if __name__ == "__main__":
    main()