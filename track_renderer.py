# graphics/track_renderer.py
import arcade
import numpy as np
from typing import List, Tuple
from core.data_manager import CarData

# Color scheme matching F1 style
COLORS = {
    'background': (10, 10, 15),
    'track': (30, 30, 40),
    'track_line': (200, 200, 200),
    'grass': (20, 40, 20),
    'kerb_red': (220, 30, 30),
    'kerb_white': (240, 240, 240),
    'drs_zone': (30, 100, 220, 100),
    'text': (255, 255, 255),
    'telemetry_bg': (20, 20, 30, 230)
}

TEAM_COLORS = {
    'VER': (0, 50, 220),    # Red Bull
    'PER': (0, 50, 220),
    'HAM': (0, 200, 180),   # Mercedes
    'RUS': (0, 200, 180),
    'LEC': (220, 0, 0),     # Ferrari
    'SAI': (220, 0, 0),
    'NOR': (255, 130, 0),   # McLaren
    'PIA': (255, 130, 0),
    'ALO': (0, 100, 80),    # Aston Martin
    'STR': (0, 100, 80),
}

class TrackRenderer(arcade.Window):
    def __init__(self, width: int = 1200, height: int = 800):
        super().__init__(width, height, "F1 Race Replay", resizable=True)
        self.set_location(50, 50)
        
        arcade.set_background_color(COLORS['background'])
        
        self.track_points: List[Tuple[float, float]] = []
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0
        self.cars: List[CarData] = []
        self.session_info = {}
        
        # UI Elements
        self.ui_batch = arcade.SpriteList()
        self.font_size = 12
        
        # Playback state
        self.is_playing = False
        self.playback_speed = 1.0
        self.current_time = 0.0
        
        # Track shape
        self.track_shape = None
        
    def setup_track(self, telemetry_points: np.ndarray):
        """Initialize track from telemetry coordinates"""
        if len(telemetry_points) == 0:
            return
            
        # Normalize coordinates
        x_coords = telemetry_points[:, 0]
        y_coords = telemetry_points[:, 1]
        
        # Center and scale
        center_x = (x_coords.max() + x_coords.min()) / 2
        center_y = (y_coords.max() + y_coords.min()) / 2
        
        width = x_coords.max() - x_coords.min()
        height = y_coords.max() - y_coords.min()
        
        # Scale to fit window with padding
        padding = 100
        scale_x = (self.width - padding * 2) / width
        scale_y = (self.height - padding * 2) / height
        self.scale = min(scale_x, scale_y) * 0.8
        
        self.offset_x = self.width / 2 - center_x * self.scale
        self.offset_y = self.height / 2 - center_y * self.scale
        
        # Transform points
        self.track_points = [
            (x * self.scale + self.offset_x, y * self.scale + self.offset_y)
            for x, y in telemetry_points
        ]
        
        # Create track shape
        self._create_track_shape()
    
    def _create_track_shape(self):
        """Create the visual track representation"""
        if len(self.track_points) < 2:
            return
            
        # Create track line with width
        self.track_lines = arcade.ShapeElementList()
        
        # Main track surface (wider)
        for i in range(len(self.track_points) - 1):
            x1, y1 = self.track_points[i]
            x2, y2 = self.track_points[i + 1]
            
            # Draw track segment
            arcade.draw_line(
                x1, y1, x2, y2,
                COLORS['track_line'], 8
            )
    
    def transform_point(self, x: float, y: float) -> Tuple[float, float]:
        """Transform world coordinates to screen coordinates"""
        return (x * self.scale + self.offset_x, y * self.scale + self.offset_y)
    
    def on_draw(self):
        """Render the frame"""
        arcade.start_render()
        
        # Draw track
        if len(self.track_points) > 1:
            # Draw track outline
            for i in range(len(self.track_points) - 1):
                x1, y1 = self.track_points[i]
                x2, y2 = self.track_points[i + 1]
                arcade.draw_line(x1, y1, x2, y2, COLORS['track_line'], 12)
                arcade.draw_line(x1, y1, x2, y2, COLORS['track'], 8)
        
        # Draw cars
        for car in self.cars:
            screen_x, screen_y = self.transform_point(car.x, car.y)
            color = TEAM_COLORS.get(car.driver_code, (200, 200, 200))
            
            # Car dot with glow effect
            arcade.draw_circle_filled(screen_x, screen_y, 8, (*color, 100))
            arcade.draw_circle_filled(screen_x, screen_y, 5, color)
            
            # Driver code label
            arcade.draw_text(
                car.driver_code,
                screen_x + 10, screen_y + 10,
                COLORS['text'], 10,
                anchor_x="left"
            )
        
        # Draw UI Panels
        self._draw_leaderboard()
        self._draw_telemetry_panel()
        self._draw_weather_panel()
        self._draw_playback_controls()
    
    def _draw_leaderboard(self):
        """Draw right-side leaderboard"""
        panel_x = self.width - 200
        panel_y = self.height - 50
        
        # Background
        arcade.draw_lrtb_rectangle_filled(
            panel_x - 10, self.width - 10,
            panel_y + 20, panel_y - len(self.cars) * 25 - 20,
            COLORS['telemetry_bg']
        )
        
        arcade.draw_text("LEADERBOARD", panel_x, panel_y, 
                        (255, 255, 255), 14, bold=True)
        
        for i, car in enumerate(self.cars[:20]):
            y_pos = panel_y - 30 - i * 22
            color = TEAM_COLORS.get(car.driver_code, (200, 200, 200))
            
            # Position number
            arcade.draw_text(f"{car.position}", panel_x, y_pos, 
                           (255, 255, 255), 11)
            
            # Driver code with team color
            arcade.draw_text(car.driver_code, panel_x + 25, y_pos, 
                           color, 11, bold=True)
            
            # Gap indicator (simplified)
            arcade.draw_text("▬", panel_x + 70, y_pos, 
                           (100, 255, 100) if i == 0 else (200, 200, 200), 10)
    
    def _draw_telemetry_panel(self):
        """Draw left-side telemetry for selected/focused car"""
        if not self.cars:
            return
            
        # Show leader's telemetry
        leader = self.cars[0]
        
        panel_x = 20
        panel_y = self.height - 50
        line_height = 20
        
        # Background
        arcade.draw_lrtb_rectangle_filled(
            panel_x - 10, panel_x + 180,
            panel_y + 20, panel_y - 200,
            COLORS['telemetry_bg']
        )
        
        arcade.draw_text(f"#{leader.position} {leader.driver_code}", 
                        panel_x, panel_y, 
                        TEAM_COLORS.get(leader.driver_code, (255, 255, 255)), 
                        16, bold=True)
        
        # Telemetry data
        data_items = [
            ("Speed", f"{int(leader.speed)} km/h"),
            ("Gear", str(leader.gear)),
            ("Throttle", f"{int(leader.throttle * 100)}%"),
            ("Brake", "ON" if leader.brake else "OFF"),
            ("DRS", "OPEN" if leader.drs else "CLOSED")
        ]
        
        for i, (label, value) in enumerate(data_items):
            y = panel_y - 35 - i * line_height
            arcade.draw_text(f"{label}:", panel_x, y, (150, 150, 150), 11)
            
            # Color coding for values
            val_color = (255, 255, 255)
            if label == "DRS" and leader.drs:
                val_color = (0, 255, 100)
            elif label == "Brake" and leader.brake:
                val_color = (255, 50, 50)
            elif label == "Speed":
                # Gradient from green to red based on speed
                speed_ratio = min(leader.speed / 350, 1.0)
                val_color = (int(255 * speed_ratio), int(255 * (1-speed_ratio)), 50)
            
            arcade.draw_text(value, panel_x + 80, y, val_color, 11, bold=True)
        
        # Throttle bar visualization
        bar_y = panel_y - 155
        arcade.draw_lrtb_rectangle_filled(
            panel_x, panel_x + 150, bar_y + 10, bar_y,
            (50, 50, 50)
        )
        arcade.draw_lrtb_rectangle_filled(
            panel_x, panel_x + int(150 * leader.throttle), 
            bar_y + 10, bar_y,
            (0, 200, 100)
        )
    
    def _draw_weather_panel(self):
        """Draw weather information"""
        if not hasattr(self, 'weather_data') or self.weather_data is None:
            return
            
        panel_x = 20
        panel_y = 200
        
        arcade.draw_lrtb_rectangle_filled(
            panel_x - 10, panel_x + 180,
            panel_y + 20, panel_y - 100,
            COLORS['telemetry_bg']
        )
        
        arcade.draw_text("WEATHER", panel_x, panel_y, 
                        (255, 255, 255), 14, bold=True)
        
        weather_items = [
            f"Track: {self.weather_data.track_temp:.1f}°C",
            f"Air: {self.weather_data.air_temp:.1f}°C",
            f"Humidity: {self.weather_data.humidity:.1f}%",
            f"Wind: {self.weather_data.wind_speed:.1f} m/s"
        ]
        
        for i, item in enumerate(weather_items):
            arcade.draw_text(item, panel_x, panel_y - 25 - i * 18, 
                           (200, 200, 200), 10)
    
    def _draw_playback_controls(self):
        """Draw playback control bar at bottom"""
        bar_y = 40
        center_x = self.width / 2
        
        # Background bar
        arcade.draw_lrtb_rectangle_filled(
            center_x - 200, center_x + 200,
            bar_y + 30, bar_y - 30,
            (30, 30, 40, 200)
        )
        
        # Play/Pause button
        btn_color = (0, 200, 100) if self.is_playing else (200, 200, 200)
        arcade.draw_circle_filled(center_x - 150, bar_y, 15, btn_color)
        
        # Speed indicator
        arcade.draw_text(f"{self.playback_speed:.1f}x", 
                        center_x - 100, bar_y - 5,
                        (255, 255, 255), 12)
        
        # Progress bar (simplified)
        arcade.draw_lrtb_rectangle_filled(
            center_x - 50, center_x + 150,
            bar_y + 5, bar_y - 5,
            (50, 50, 60)
        )
    
    def update_cars(self, cars: List[CarData]):
        """Update car positions"""
        self.cars = cars
    
    def set_weather(self, weather_data):
        """Set weather data for display"""
        self.weather_data = weather_data
    
    def on_update(self, delta_time):
        """Update animation"""
        pass
    
    def on_key_press(self, key, modifiers):
        """Handle keyboard controls"""
        if key == arcade.key.SPACE:
            self.is_playing = not self.is_playing
        elif key == arcade.key.LEFT:
            self.playback_speed = max(0.25, self.playback_speed - 0.25)
        elif key == arcade.key.RIGHT:
            self.playback_speed = min(4.0, self.playback_speed + 0.25)