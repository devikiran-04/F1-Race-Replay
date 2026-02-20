# core/data_manager.py
import fastf1
import pandas as pd
import numpy as np
from typing import Optional, Dict, List
from dataclasses import dataclass
from datetime import timedelta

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
    lap_time: Optional[timedelta] = None

@dataclass
class WeatherData:
    track_temp: float
    air_temp: float
    humidity: float
    wind_speed: float
    wind_direction: str
    rain: bool

class F1DataManager:
    def __init__(self):
        fastf1.Cache.enable_cache('f1_cache')
        self.session = None
        self.lap_data = None
        self.telemetry_data = {}
        self.weather_data = None
        self.current_time = 0.0
        
    def load_race(self, year: int, gp: str, session_type: str = 'R'):
        """Load race session data"""
        self.session = fastf1.get_session(year, gp, session_type)
        self.session.load()
        
        # Get lap data for all drivers
        self.lap_data = self.session.laps
        
        # Load weather data
        self._load_weather_data()
        
        # Pre-process telemetry for smooth playback
        self._process_telemetry()
        
    def _load_weather_data(self):
        """Extract weather information"""
        weather = self.session.weather_data
        if not weather.empty:
            self.weather_data = WeatherData(
                track_temp=weather['TrackTemp'].mean(),
                air_temp=weather['AirTemp'].mean(),
                humidity=weather['Humidity'].mean(),
                wind_speed=weather['WindSpeed'].mean(),
                wind_direction=weather['WindDirection'].iloc[-1] if 'WindDirection' in weather else 'N/A',
                rain=weather['Rainfall'].any() if 'Rainfall' in weather else False
            )
    
    def _process_telemetry(self):
        """Process telemetry data for all drivers"""
        drivers = self.lap_data['Driver'].unique()
        
        for driver in drivers:
            driver_laps = self.lap_data.pick_driver(driver)
            if not driver_laps.empty:
                # Get telemetry from fastest lap or first lap
                lap = driver_laps.pick_fastest() if len(driver_laps) > 0 else driver_laps.iloc[0]
                
                try:
                    tel = lap.get_telemetry()
                    if tel is not None and not tel.empty:
                        # Add time offset for synchronization
                        tel['Time'] = tel['Time'].dt.total_seconds()
                        tel['Driver'] = driver
                        self.telemetry_data[driver] = tel
                except Exception as e:
                    print(f"Could not load telemetry for {driver}: {e}")
    
    def get_frame_data(self, timestamp: float) -> List[CarData]:
        """Get car positions and telemetry for specific timestamp"""
        cars = []
        
        for driver, telemetry in self.telemetry_data.items():
            # Find closest timestamp
            idx = (telemetry['Time'] - timestamp).abs().argsort()[0]
            row = telemetry.iloc[idx]
            
            car_data = CarData(
                driver_code=driver,
                position=int(row.get('Position', 0)),
                x=row.get('X', 0),
                y=row.get('Y', 0),
                speed=row.get('Speed', 0),
                throttle=row.get('Throttle', 0),
                brake=bool(row.get('Brake', False)),
                gear=int(row.get('nGear', 0)),
                drs=bool(row.get('DRS', False))
            )
            cars.append(car_data)
        
        # Sort by position
        cars.sort(key=lambda x: x.position)
        return cars
    
    def get_session_info(self) -> Dict:
        """Get general session information"""
        return {
            'name': self.session.event['EventName'],
            'date': self.session.date,
            'total_laps': self.session.total_laps,
            'drivers': list(self.telemetry_data.keys())
        }