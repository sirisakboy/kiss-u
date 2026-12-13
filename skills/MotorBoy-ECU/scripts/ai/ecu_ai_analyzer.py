#!/usr/bin/env python3
"""
ECU-M AI Analysis Module
โมดูลวิเคราะห์ข้อมูล ECU ด้วย AI/ML
รองรับ: Anomaly Detection, Performance Analysis, Fuel Optimization
"""

import json
import os
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from collections import deque
import statistics
import math

# ============================================================================
# Data Classes
# ============================================================================
@dataclass
class SensorReading:
    """ข้อมูล Sensor แต่ละครั้ง"""
    timestamp: str
    rpm: int
    tps: int
    afr: float
    coolant_temp: int
    battery: float
    map_sensor: int
    iat: int

@dataclass
class AnalysisResult:
    """ผลการวิเคราะห์"""
    status: str  # "normal", "warning", "critical"
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    efficiency_score: float = 0.0
    health_score: float = 0.0

@dataclass
class AFRTable:
    """ตาราง AFR สำหรับ Autotune"""
    rpm_bins: List[int] = field(default_factory=list)
    tps_bins: List[int] = field(default_factory=list)
    afr_target: List[List[float]] = field(default_factory=list)
    afr_current: List[List[float]] = field(default_factory=list)
    afr_learned: List[List[float]] = field(default_factory=list)

# ============================================================================
# Data Logger
# ============================================================================
class DataLogger:
    """บันทึกข้อมูล sensor ลงไฟล์"""

    def __init__(self, log_dir: str = "~/ecu-logs"):
        self.log_dir = os.path.expanduser(log_dir)
        self.current_file: Optional[str] = None
        self.session_id = ""
        os.makedirs(self.log_dir, exist_ok=True)

    def start_session(self) -> str:
        """เริ่ม session ใหม่"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_id = timestamp
        self.current_file = os.path.join(self.log_dir, f"session_{timestamp}.json")
        
        data = {
            "session_id": self.session_id,
            "start_time": datetime.now().isoformat(),
            "records": []
        }
        
        with open(self.current_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        return self.session_id

    def log_data(self, sensor_data):
        """บันทึกข้อมูล sensor"""
        if not self.current_file:
            self.start_session()
        
        try:
            with open(self.current_file, 'r') as f:
                data = json.load(f)
            
            data["records"].append({
                "timestamp": datetime.now().isoformat(),
                "rpm": getattr(sensor_data, 'rpm', 0),
                "tps": getattr(sensor_data, 'tps', 0),
                "afr": getattr(sensor_data, 'afr', 14.7),
                "coolant_temp": getattr(sensor_data, 'coolant_temp', 0),
                "battery": getattr(sensor_data, 'battery', 12.5),
                "map_sensor": getattr(sensor_data, 'map_sensor', 0),
                "iat": getattr(sensor_data, 'iat', 0)
            })
            
            with open(self.current_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Log error: {e}")

    def stop_session(self):
        """หยุด session"""
        if self.current_file:
            try:
                with open(self.current_file, 'r') as f:
                    data = json.load(f)
                data["end_time"] = datetime.now().isoformat()
                with open(self.current_file, 'w') as f:
                    json.dump(data, f, indent=2)
            except (IOError, OSError, json.JSONDecodeError):
                pass
            self.current_file = None

    def get_log_files(self) -> List[str]:
        """แสดงไฟล์ log ทั้งหมด"""
        files = []
        for f in os.listdir(self.log_dir):
            if f.endswith('.json'):
                files.append(os.path.join(self.log_dir, f))
        return sorted(files, reverse=True)

# ============================================================================
# AI Analysis Engine
# ============================================================================
class ECUAIAnalyzer:
    """
    AI Analysis Engine สำหรับวิเคราะห์ข้อมูล ECU
    ใช้กฎและสถิติในการวิเคราะห์ (สามารถขยายเป็น ML ได้)
    """

    def __init__(self):
        # ค่ามาตรฐาน
        self.afr_target_stoich = 14.7
        self.afr_target_power = 12.5
        self.afr_target_economy = 15.0
        
        # RPM Zones
        self.rpm_idle = (0, 1000)
        self.rpm_low = (1000, 3000)
        self.rpm_mid = (3000, 6000)
        self.rpm_high = (6000, 10000)
        
        # ข้อมูลประวัติสำหรับวิเคราะห์แนวโน้ม
        self.history: deque = deque(maxlen=1000)
        self.baseline_data: Optional[Dict] = None

    def add_reading(self, reading: SensorReading):
        """เพิ่มข้อมูลอ่านค่า"""
        self.history.append(reading)

    def load_log_file(self, filepath: str) -> int:
        """โหลดข้อมูลจาก log file"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            count = 0
            for record in data.get('records', []):
                reading = SensorReading(
                    timestamp=record.get('timestamp', ''),
                    rpm=record.get('rpm', 0),
                    tps=record.get('tps', 0),
                    afr=record.get('afr', 14.7),
                    coolant_temp=record.get('coolant_temp', 0),
                    battery=record.get('battery', 12.5),
                    map_sensor=record.get('map_sensor', 0),
                    iat=record.get('iat', 0)
                )
                self.add_reading(reading)
                count += 1
            
            return count
        except Exception as e:
            print(f"Error loading log file: {e}")
            return 0

    def analyze_current(self, reading: SensorReading) -> AnalysisResult:
        """วิเคราะห์ข้อมูลปัจจุบัน"""
        result = AnalysisResult(status="normal")
        
        # 1. วิเคราะห์ AFR
        afr_analysis = self._analyze_afr(reading)
        result.issues.extend(afr_analysis['issues'])
        result.recommendations.extend(afr_analysis['recommendations'])
        
        # 2. วิเคราะห์อุณหภูมิ
        temp_analysis = self._analyze_temperature(reading)
        result.issues.extend(temp_analysis['issues'])
        result.recommendations.extend(temp_analysis['recommendations'])
        
        # 3. วิเคราะห์แบตเตอรี่
        battery_analysis = self._analyze_battery(reading)
        result.issues.extend(battery_analysis['issues'])
        result.recommendations.extend(battery_analysis['recommendations'])
        
        # 4. วิเคราะห์ RPM และ TPS
        performance_analysis = self._analyze_performance(reading)
        result.issues.extend(performance_analysis['issues'])
        result.recommendations.extend(performance_analysis['recommendations'])
        
        # คำนวณคะแนน
        result.health_score = self._calculate_health_score(reading)
        result.efficiency_score = self._calculate_efficiency_score(reading)
        
        # กำหนดสถานะรวม
        if result.health_score < 50 or any("critical" in issue.lower() for issue in result.issues):
            result.status = "critical"
        elif result.health_score < 75 or result.efficiency_score < 60:
            result.status = "warning"
        
        return result

    def _analyze_afr(self, reading: SensorReading) -> Dict:
        """วิเคราะห์ AFR"""
        issues = []
        recommendations = []
        
        # ตรวจสอบ AFR ตามช่วงการทำงาน
        if reading.rpm < 1000:  # Idle
            if reading.afr < 13.5 or reading.afr > 15.0:
                issues.append(f"⚠️ AFR at idle is off: {reading.afr:.1f} (expected 14.0-14.7)")
                recommendations.append("Adjust idle mixture")
        elif reading.tps > 80:  # Wide Open Throttle
            if reading.afr < 11.5 or reading.afr > 13.5:
                issues.append(f"⚠️ AFR at WOT is off: {reading.afr:.1f} (expected 12.0-13.0)")
                recommendations.append("Enrich high load mixture")
        else:  # Cruise
            if reading.afr < 14.0 or reading.afr > 15.5:
                issues.append(f"⚠️ AFR at cruise is off: {reading.afr:.1f} (expected 14.5-15.0)")
                recommendations.append("Adjust cruise mixture for better economy")
        
        # ตรวจสอบความผิดปกติ
        if reading.afr < 11.0:
            issues.append("🔴 Too Rich - Risk of engine damage")
            recommendations.append("Immediately check fuel pressure and injector pulse width")
        elif reading.afr > 16.0:
            issues.append("🔴 Too Lean - Risk of overheating")
            recommendations.append("Immediately check for vacuum leaks and fuel delivery")
        
        return {'issues': issues, 'recommendations': recommendations}

    def _analyze_temperature(self, reading: SensorReading) -> Dict:
        """วิเคราะห์อุณหภูมิ"""
        issues = []
        recommendations = []
        
        if reading.coolant_temp < 60:
            issues.append(f"⚠️ Engine too cold: {reading.coolant_temp}°C")
            recommendations.append("Check thermostat and warming up time")
        elif reading.coolant_temp > 105:
            issues.append("🔴 Engine Overheating!")
            recommendations.append("Check cooling system immediately")
        elif reading.coolant_temp > 95:
            issues.append(f"⚠️ Engine running hot: {reading.coolant_temp}°C")
            recommendations.append("Monitor closely, check radiator and coolant level")
        
        # วิเคราะห์ IAT
        if reading.iat > 50:
            issues.append(f"⚠️ High Intake Air Temp: {reading.iat}°C")
            recommendations.append("Consider cold air intake or intercooler upgrade")
        
        return {'issues': issues, 'recommendations': recommendations}

    def _analyze_battery(self, reading: SensorReading) -> Dict:
        """วิเคราะห์แบตเตอรี่"""
        issues = []
        recommendations = []
        
        if reading.battery < 12.0:
            issues.append("🔴 Low Battery Voltage!")
            recommendations.append("Check charging system and battery health")
        elif reading.battery > 15.0:
            issues.append("🔴 Overcharging!")
            recommendations.append("Check alternator regulator")
        elif reading.battery < 13.0 and reading.rpm > 2000:
            issues.append(f"⚠️ Charging system may be weak: {reading.battery:.1f}V")
            recommendations.append("Test alternator output")
        
        return {'issues': issues, 'recommendations': recommendations}

    def _analyze_performance(self, reading: SensorReading) -> Dict:
        """วิเคราะห์ประสิทธิภาพ"""
        issues = []
        recommendations = []
        
        # วิเคราะห์ความสัมพันธ์ RPM-TPS
        if reading.tps > 50 and reading.rpm < 2000:
            issues.append(f"⚠️ High load at low RPM: TPS={reading.tps}%, RPM={reading.rpm}")
            recommendations.append("Downshift to avoid engine lugging")
        
        # วิเคราะห์ MAP
        if reading.map_sensor > 90 and reading.rpm < 3000:
            issues.append(f"⚠️ High MAP at low RPM: {reading.map_sensor} kPa")
            recommendations.append("Check for exhaust restriction or timing issues")
        
        return {'issues': issues, 'recommendations': recommendations}

    def _calculate_health_score(self, reading: SensorReading) -> float:
        """คำนวณคะแนนสุขภาพเครื่องยนต์ (0-100)"""
        score = 100.0
        
        # AFR scoring
        afr_deviation = abs(reading.afr - 14.7)
        score -= min(30, afr_deviation * 10)
        
        # Temperature scoring
        if 75 <= reading.coolant_temp <= 95:
            pass  # Optimal
        elif reading.coolant_temp < 60 or reading.coolant_temp > 105:
            score -= 20
        else:
            score -= 10
        
        # Battery scoring
        if 13.5 <= reading.battery <= 14.5:
            pass  # Optimal
        elif reading.battery < 12.0 or reading.battery > 15.0:
            score -= 20
        else:
            score -= 10
        
        return max(0, min(100, score))

    def _calculate_efficiency_score(self, reading: SensorReading) -> float:
        """คำนวณคะแนนประสิทธิภาพ (0-100)"""
        score = 100.0
        
        # AFR efficiency (closer to target = better)
        if reading.tps < 30:  # Cruise/Idle
            afr_target = 14.7
        else:
            afr_target = 13.0
        
        afr_efficiency = 100 - abs(reading.afr - afr_target) * 10
        score *= (afr_efficiency / 100)
        
        # TPS-RPM correlation
        tps_rpm_ratio = reading.rpm / (reading.tps + 1)
        if 50 <= tps_rpm_ratio <= 150:
            score *= 1.0
        else:
            score *= 0.9
        
        return max(0, min(100, score))

    def analyze_trend(self) -> Dict:
        """วิเคราะห์แนวโน้มจากข้อมูลประวัติ"""
        if len(self.history) < 10:
            return {'status': 'insufficient_data', 'message': 'Need more data points'}
        
        rpm_values = [r.rpm for r in self.history]
        afr_values = [r.afr for r in self.history]
        temp_values = [r.coolant_temp for r in self.history]
        
        trend = {
            'rpm_avg': statistics.mean(rpm_values),
            'rpm_std': statistics.stdev(rpm_values) if len(rpm_values) > 1 else 0,
            'afr_avg': statistics.mean(afr_values),
            'afr_std': statistics.stdev(afr_values) if len(afr_values) > 1 else 0,
            'temp_avg': statistics.mean(temp_values),
            'temp_max': max(temp_values),
            'data_points': len(self.history)
        }
        
        # วิเคราะห์ความเสถียร
        if trend['afr_std'] > 1.0:
            trend['afr_stability'] = 'unstable'
        elif trend['afr_std'] > 0.5:
            trend['afr_stability'] = 'moderate'
        else:
            trend['afr_stability'] = 'stable'
        
        return trend

    def generate_report(self, output_file: Optional[str] = None) -> str:
        """สร้างรายงานผลการวิเคราะห์"""
        if not self.history:
            return "No data available for analysis"
        
        report = []
        report.append("=" * 60)
        report.append("  🏍️ ECU-M AI Analysis Report")
        report.append("=" * 60)
        report.append(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"  Data Points: {len(self.history)}")
        report.append("")
        
        # แนวโน้ม
        trend = self.analyze_trend()
        report.append("📊 Trend Analysis:")
        report.append(f"  Avg RPM: {trend.get('rpm_avg', 0):.0f} (±{trend.get('rpm_std', 0):.0f})")
        report.append(f"  Avg AFR: {trend.get('afr_avg', 0):.1f} (±{trend.get('afr_std', 0):.2f})")
        report.append(f"  AFR Stability: {trend.get('afr_stability', 'N/A')}")
        report.append(f"  Avg Temp: {trend.get('temp_avg', 0):.0f}°C (Max: {trend.get('temp_max', 0)}°C)")
        report.append("")
        
        # คะแนน
        latest = self.history[-1]
        health = self._calculate_health_score(latest)
        efficiency = self._calculate_efficiency_score(latest)
        
        report.append("📈 Scores:")
        report.append(f"  Health Score: {health:.1f}/100")
        report.append(f"  Efficiency Score: {efficiency:.1f}/100")
        report.append("")
        
        # ปัญหาและคำแนะนำ
        result = self.analyze_current(latest)
        if result.issues:
            report.append("⚠️ Issues Found:")
            for issue in result.issues:
                report.append(f"  {issue}")
            report.append("")
        
        if result.recommendations:
            report.append("💡 Recommendations:")
            for rec in result.recommendations:
                report.append(f"  • {rec}")
            report.append("")
        
        report.append("=" * 60)
        
        report_text = "\n".join(report)
        
        if output_file:
            with open(output_file, 'w') as f:
                f.write(report_text)
        
        return report_text

# ============================================================================
# Autotune Engine
# ============================================================================
class AutotuneEngine:
    """
    Autotune Engine สำหรับปรับจูน AFR อัตโนมัติ
    ใช้การเรียนรู้จากข้อมูลจริง
    """

    def __init__(self):
        # bins
        self.rpm_bins = [1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000]
        self.tps_bins = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
        
        # AFR tables
        self.afr_target = self._init_afr_table()
        self.afr_learned = self._init_afr_table()
        self.afr_correction = self._init_afr_table()
        
        # ข้อมูลสำหรับเรียนรู้
        self.learning_data: Dict[Tuple[int, int], List[float]] = {}
        self.confidence: Dict[Tuple[int, int], float] = {}

    def _init_afr_table(self) -> List[List[float]]:
        """เริ่มต้นตาราง AFR"""
        table = []
        for rpm in self.rpm_bins:
            row = []
            for tps in self.tps_bins:
                if rpm < 2000:  # Low RPM
                    if tps < 30:
                        row.append(14.7)  # Economy
                    else:
                        row.append(13.5)
                elif rpm < 5000:  # Mid RPM
                    if tps < 50:
                        row.append(14.7)
                    else:
                        row.append(13.0)
                else:  # High RPM
                    row.append(12.8)  # Power
            table.append(row)
        return table

    def _get_bin_index(self, rpm: int, tps: int) -> Tuple[int, int]:
        """หา index ในตารางจาก RPM และ TPS"""
        rpm_idx = 0
        for i, bin_val in enumerate(self.rpm_bins):
            if rpm >= bin_val:
                rpm_idx = i
            else:
                break
        
        tps_idx = 0
        for i, bin_val in enumerate(self.tps_bins):
            if tps >= bin_val:
                tps_idx = i
            else:
                break
        
        return (min(rpm_idx, len(self.rpm_bins) - 1), 
                min(tps_idx, len(self.tps_bins) - 1))

    def learn(self, rpm: int, tps: int, afr: float):
        """เรียนรู้ค่า AFR จากข้อมูลจริง"""
        idx = self._get_bin_index(rpm, tps)
        key = idx
        
        if key not in self.learning_data:
            self.learning_data[key] = []
        
        self.learning_data[key].append(afr)
        
        # อัพเดทเมื่อมีข้อมูลเพียงพอ
        if len(self.learning_data[key]) >= 10:
            avg_afr = statistics.mean(self.learning_data[key][-20:])  # ใช้ 20 ค่าล่าสุด
            target = self.afr_target[idx[0]][idx[1]]
            
            # คำนวณ correction
            correction = (afr - target) / target * 100
            self.afr_correction[idx[0]][idx[1]] = correction
            
            # อัพเดท confidence
            self.confidence[key] = min(100, len(self.learning_data[key]) * 5)

    def get_correction(self, rpm: int, tps: int) -> float:
        """ดึงค่า correction สำหรับ RPM และ TPS ปัจจุบัน"""
        idx = self._get_bin_index(rpm, tps)
        return self.afr_correction[idx[0]][idx[1]]

    def get_learned_afr(self, rpm: int, tps: int) -> float:
        """ดึงค่า AFR ที่เรียนรู้แล้ว"""
        idx = self._get_bin_index(rpm, tps)
        target = self.afr_target[idx[0]][idx[1]]
        correction = self.afr_correction[idx[0]][idx[1]]
        return target * (1 + correction / 100)

    def export_table(self) -> Dict:
        """ส่งออกตาราง AFR"""
        return {
            'rpm_bins': self.rpm_bins,
            'tps_bins': self.tps_bins,
            'afr_target': self.afr_target,
            'afr_learned': self.afr_learned,
            'afr_correction': self.afr_correction,
            'confidence': {str(k): v for k, v in self.confidence.items()}
        }

    def save_table(self, filepath: str):
        """บันทึกตาราง AFR ลงไฟล์"""
        data = self.export_table()
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_table(self, filepath: str):
        """โหลดตาราง AFR จากไฟล์"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            self.rpm_bins = data.get('rpm_bins', self.rpm_bins)
            self.tps_bins = data.get('tps_bins', self.tps_bins)
            self.afr_target = data.get('afr_target', self.afr_target)
            self.afr_learned = data.get('afr_learned', self.afr_learned)
            self.afr_correction = data.get('afr_correction', self.afr_correction)
        except Exception as e:
            print(f"Error loading table: {e}")

    def generate_report(self) -> str:
        """สร้างรายงาน Autotune"""
        report = []
        report.append("=" * 60)
        report.append("  🔧 Autotune AFR Table Report")
        report.append("=" * 60)
        report.append("")
        
        # แสดงตาราง
        report.append("RPM \\ TPS:  ", end="")
        header = "  ".join([f"{t:>5}" for t in self.tps_bins])
        report.append(header)
        report.append("-" * 60)
        
        for i, rpm in enumerate(self.rpm_bins):
            row = self.afr_correction[i]
            row_str = "  ".join([f"{v:>5.1f}" for v in row])
            report.append(f"{rpm:>4}: {row_str}")
        
        report.append("")
        report.append("Values shown: Correction % (positive = add fuel, negative = remove fuel)")
        report.append("=" * 60)
        
        return "\n".join(report)


# ============================================================================
# Main Functions
# ============================================================================
def analyze_log_file(filepath: str, output_file: Optional[str] = None) -> str:
    """วิเคราะห์ log file"""
    analyzer = ECUAIAnalyzer()
    count = analyzer.load_log_file(filepath)
    print(f"Loaded {count} data points from {filepath}")
    
    report = analyzer.generate_report(output_file)
    print(report)
    return report


def main():
    """ทดสอบโมดูล"""
    print("🏍️ ECU-M AI Analysis Module")
    print("=" * 40)
    
    # สร้างข้อมูลทดสอบ
    analyzer = ECUAIAnalyzer()
    autotune = AutotuneEngine()
    
    # จำลองข้อมูล
    import random
    for i in range(100):
        rpm = random.randint(1000, 7000)
        tps = random.randint(10, 90)
        afr = random.uniform(13.5, 15.0)
        temp = random.randint(70, 95)
        battery = random.uniform(13.0, 14.5)
        
        reading = SensorReading(
            timestamp=datetime.now().isoformat(),
            rpm=rpm, tps=tps, afr=afr,
            coolant_temp=temp, battery=battery,
            map_sensor=random.randint(30, 80),
            iat=random.randint(25, 45)
        )
        
        analyzer.add_reading(reading)
        autotune.learn(rpm, tps, afr)
    
    # แสดงรายงาน
    print("\n📊 Analysis Report:")
    print(analyzer.generate_report())
    
    print("\n🔧 Autotune Report:")
    print(autotune.generate_report())


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    main()
