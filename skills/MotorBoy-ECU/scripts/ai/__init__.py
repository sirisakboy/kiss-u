"""
ECU-M AI Models Package
โมดูล AI และ Autotune สำหรับ ECU-M Project
"""

from ai_models.ecu_ai_analyzer import ECUAIAnalyzer, SensorReading, AnalysisResult, AFRTable, AutotuneEngine, DataLogger
from ai_models.autotune_engine import AutotuneController, FuelTable, IgnitionTable, TuningSession

__version__ = "1.0.1"
__all__ = [
    'ECUAIAnalyzer',
    'SensorReading',
    'AnalysisResult',
    'AFRTable',
    'AutotuneEngine',
    'DataLogger',
    'AutotuneController',
    'FuelTable',
    'IgnitionTable',
    'TuningSession'
]
