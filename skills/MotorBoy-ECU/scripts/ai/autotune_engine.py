#!/usr/bin/env python3
"""
ECU-M Autotune Module
ระบบปรับจูนอัตโนมัติสำหรับ ECU
รองรับ: AFR Learning, Fuel Table Optimization, Ignition Timing
"""

import json
import os
import time
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
import statistics
import math

# ============================================================================
# Constants
# ============================================================================
DEFAULT_RPM_BINS = [1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000]
DEFAULT_TPS_BINS = [5, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90, 100]

# AFR Targets
AFR_TARGET_STOICH = 14.7
AFR_TARGET_POWER = 12.5
AFR_TARGET_CRUISE = 14.7
AFR_TARGET_IDLE = 14.0

# Ignition Timing (degrees BTDC)
IGNITION_MAX_ADVANCE = 35
IGNITION_IDLE = 10
IGNITION_MAX_RETARD = 5

# ============================================================================
# Data Classes
# ============================================================================
@dataclass
class FuelCell:
    """เซลล์เชื้อเพลิงในตาราง"""
    target_afr: float = 14.7
    learned_afr: float = 14.7
    correction_percent: float = 0.0
    sample_count: int = 0
    last_update: float = 0.0
    confidence: float = 0.0

@dataclass
class IgnitionCell:
    """เซลล์จุดระเบิดในตาราง"""
    timing_advance: float = 20.0
    learned_timing: float = 20.0
    knock_count: int = 0
    sample_count: int = 0

@dataclass
class TuningSession:
    """เซสชั่นการจูน"""
    session_id: str
    start_time: str
    end_time: Optional[str] = None
    rpm_range: Tuple[int, int] = (0, 0)
    tps_range: Tuple[int, int] = (0, 0)
    total_samples: int = 0
    corrections_made: int = 0

# ============================================================================
# Fuel Table
# ============================================================================
class FuelTable:
    """ตารางเชื้อเพลิงสำหรับ Autotune"""

    def __init__(self, rpm_bins: List[int] = None, tps_bins: List[int] = None):
        self.rpm_bins = rpm_bins or DEFAULT_RPM_BINS
        self.tps_bins = tps_bins or DEFAULT_TPS_BINS
        
        # สร้างตาราง
        self.cells: List[List[FuelCell]] = []
        self._init_cells()

    def _init_cells(self):
        """เริ่มต้นเซลล์"""
        self.cells = []
        for rpm in self.rpm_bins:
            row = []
            for tps in self.tps_bins:
                cell = FuelCell()
                
                # กำหนด target AFR ตามโซน
                if rpm < 2000:
                    if tps < 20:
                        cell.target_afr = AFR_TARGET_IDLE
                    else:
                        cell.target_afr = AFR_TARGET_CRUISE
                elif rpm < 5000:
                    if tps < 50:
                        cell.target_afr = AFR_TARGET_CRUISE
                    else:
                        cell.target_afr = 13.5
                else:
                    if tps < 70:
                        cell.target_afr = 13.0
                    else:
                        cell.target_afr = AFR_TARGET_POWER
                
                row.append(cell)
            self.cells.append(row)

    def get_cell(self, rpm: int, tps: int) -> Tuple[int, int, FuelCell]:
        """ดึงเซลล์จาก RPM และ TPS"""
        rpm_idx = self._get_rpm_index(rpm)
        tps_idx = self._get_tps_index(tps)
        return (rpm_idx, tps_idx, self.cells[rpm_idx][tps_idx])

    def _get_rpm_index(self, rpm: int) -> int:
        """หา index ของ RPM"""
        for i in range(len(self.rpm_bins) - 1, -1, -1):
            if rpm >= self.rpm_bins[i]:
                return min(i, len(self.rpm_bins) - 1)
        return 0

    def _get_tps_index(self, tps: int) -> int:
        """หา index ของ TPS"""
        for i in range(len(self.tps_bins) - 1, -1, -1):
            if tps >= self.tps_bins[i]:
                return min(i, len(self.tps_bins) - 1)
        return 0

    def update_cell(self, rpm: int, tps: int, measured_afr: float):
        """อัพเดทเซลล์ด้วยค่า AFR ที่วัดได้"""
        rpm_idx, tps_idx, cell = self.get_cell(rpm, tps)
        
        # เพิ่มจำนวน sample
        cell.sample_count += 1
        cell.last_update = time.time()
        
        # คำนวณ correction (แบบ exponential moving average)
        alpha = 0.1  # Learning rate
        error = (measured_afr - cell.target_afr) / cell.target_afr * 100
        cell.correction_percent = cell.correction_percent * (1 - alpha) + error * alpha
        
        # อัพเดท learned AFR
        cell.learned_afr = cell.target_afr * (1 + cell.correction_percent / 100)
        
        # อัพเดท confidence
        cell.confidence = min(100, cell.sample_count * 2)

    def get_correction(self, rpm: int, tps: int) -> float:
        """ดึงค่า correction"""
        _, _, cell = self.get_cell(rpm, tps)
        return cell.correction_percent

    def get_target_afr(self, rpm: int, tps: int) -> float:
        """ดึงค่า target AFR"""
        _, _, cell = self.get_cell(rpm, tps)
        return cell.learned_afr

    def interpolate_afr(self, rpm: int, tps: int) -> float:
        """Interpolate ค่า AFR จากเซลล์รอบข้าง"""
        rpm_idx = self._get_rpm_index(rpm)
        tps_idx = self._get_tps_index(tps)
        
        # Boundary check
        if rpm_idx >= len(self.rpm_bins) - 1:
            rpm_idx = len(self.rpm_bins) - 2
        if tps_idx >= len(self.tps_bins) - 1:
            tps_idx = len(self.tps_bins) - 2
        
        # ดึงเซลล์ 4 มุม
        c00 = self.cells[rpm_idx][tps_idx]
        c01 = self.cells[rpm_idx][tps_idx + 1]
        c10 = self.cells[rpm_idx + 1][tps_idx]
        c11 = self.cells[rpm_idx + 1][tps_idx + 1]
        
        # คำนวณน้ำหนัก
        # Avoid division by zero if adjacent bins are identical
        rpm_step = self.rpm_bins[rpm_idx + 1] - self.rpm_bins[rpm_idx]
        tps_step = self.tps_bins[tps_idx + 1] - self.tps_bins[tps_idx]
        rpm_weight = (rpm - self.rpm_bins[rpm_idx]) / rpm_step if rpm_step > 0 else 0.0
        tps_weight = (tps - self.tps_bins[tps_idx]) / tps_step if tps_step > 0 else 0.0
        
        # Bilinear interpolation
        v0 = c00.learned_afr * (1 - tps_weight) + c01.learned_afr * tps_weight
        v1 = c10.learned_afr * (1 - tps_weight) + c11.learned_afr * tps_weight
        
        return v0 * (1 - rpm_weight) + v1 * rpm_weight

    def export(self) -> Dict:
        """ส่งออกตาราง"""
        data = {
            'rpm_bins': self.rpm_bins,
            'tps_bins': self.tps_bins,
            'cells': []
        }
        
        for i, row in enumerate(self.cells):
            row_data = []
            for j, cell in enumerate(row):
                row_data.append({
                    'target_afr': cell.target_afr,
                    'learned_afr': cell.learned_afr,
                    'correction_percent': cell.correction_percent,
                    'sample_count': cell.sample_count,
                    'confidence': cell.confidence
                })
            data['cells'].append(row_data)
        
        return data

    def save(self, filepath: str):
        """บันทึกตาราง"""
        data = self.export()
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)

    def load(self, filepath: str):
        """โหลดตาราง"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            self.rpm_bins = data.get('rpm_bins', self.rpm_bins)
            self.tps_bins = data.get('tps_bins', self.tps_bins)
            
            cells_data = data.get('cells', [])
            for i, row_data in enumerate(cells_data):
                if i < len(self.cells):
                    for j, cell_data in enumerate(row_data):
                        if j < len(self.cells[i]):
                            cell = self.cells[i][j]
                            cell.target_afr = cell_data.get('target_afr', cell.target_afr)
                            cell.learned_afr = cell_data.get('learned_afr', cell.learned_afr)
                            cell.correction_percent = cell_data.get('correction_percent', cell.correction_percent)
                            cell.sample_count = cell_data.get('sample_count', 0)
                            cell.confidence = cell_data.get('confidence', 0)
        except Exception as e:
            print(f"Error loading fuel table: {e}")

    def print_table(self, title: str = "Fuel Table"):
        """พิมพ์ตาราง"""
        print(f"\n{'='*70}")
        print(f"  {title}")
        print(f"{'='*70}")
        
        # Header
        header = "RPM \\ TPS: " + "  ".join([f"{t:>5}" for t in self.tps_bins])
        print(header)
        print("-" * 70)
        
        # Rows
        for i, rpm in enumerate(self.rpm_bins):
            row = self.cells[i]
            values = [f"{c.learned_afr:>5.1f}" for c in row]
            print(f"{rpm:>4}: " + "  ".join(values))
        
        print("=" * 70)

# ============================================================================
# Ignition Table
# ============================================================================
class IgnitionTable:
    """ตารางจุดระเบิด"""

    def __init__(self, rpm_bins: List[int] = None, tps_bins: List[int] = None):
        self.rpm_bins = rpm_bins or DEFAULT_RPM_BINS
        self.tps_bins = tps_bins or DEFAULT_TPS_BINS
        
        self.cells: List[List[IgnitionCell]] = []
        self._init_cells()

    def _init_cells(self):
        """เริ่มต้นเซลล์"""
        self.cells = []
        for rpm in self.rpm_bins:
            row = []
            for tps in self.tps_bins:
                cell = IgnitionCell()
                
                # กำหนด timing เบื้องต้น
                if rpm < 1500:
                    cell.timing_advance = IGNITION_IDLE
                elif rpm < 4000:
                    cell.timing_advance = 20 + (rpm / 4000) * 10
                else:
                    cell.timing_advance = IGNITION_MAX_ADVANCE
                
                # ลด timing ที่ TPS สูง
                if tps > 80:
                    cell.timing_advance *= 0.9
                
                row.append(cell)
            self.cells.append(row)

    def get_cell(self, rpm: int, tps: int) -> Tuple[int, int, IgnitionCell]:
        """ดึงเซลล์"""
        rpm_idx = 0
        for i in range(len(self.rpm_bins) - 1, -1, -1):
            if rpm >= self.rpm_bins[i]:
                rpm_idx = min(i, len(self.rpm_bins) - 1)
                break
        
        tps_idx = 0
        for i in range(len(self.tps_bins) - 1, -1, -1):
            if tps >= self.tps_bins[i]:
                tps_idx = min(i, len(self.tps_bins) - 1)
                break
        
        return (rpm_idx, tps_idx, self.cells[rpm_idx][tps_idx])

    def update_timing(self, rpm: int, tps: int, knock_detected: bool, optimal_timing: float = None):
        """อัพเดท timing"""
        _, _, cell = self.get_cell(rpm, tps)
        
        cell.sample_count += 1
        
        if knock_detected:
            cell.knock_count += 1
            cell.learned_timing = max(IGNITION_MAX_RETARD, cell.learned_timing - 2)
        elif optimal_timing:
            # เรียนรู้จาก optimal timing
            alpha = 0.05
            cell.learned_timing = cell.learned_timing * (1 - alpha) + optimal_timing * alpha
        
        cell.timing_advance = cell.learned_timing

    def get_timing(self, rpm: int, tps: int) -> float:
        """ดึงค่า timing"""
        _, _, cell = self.get_cell(rpm, tps)
        return cell.timing_advance

    def export(self) -> Dict:
        """ส่งออกตาราง"""
        data = {
            'rpm_bins': self.rpm_bins,
            'tps_bins': self.tps_bins,
            'cells': []
        }
        
        for row in self.cells:
            row_data = []
            for cell in row:
                row_data.append({
                    'timing_advance': cell.timing_advance,
                    'learned_timing': cell.learned_timing,
                    'knock_count': cell.knock_count,
                    'sample_count': cell.sample_count
                })
            data['cells'].append(row_data)
        
        return data

    def save(self, filepath: str):
        """บันทึกตาราง"""
        with open(filepath, 'w') as f:
            json.dump(self.export(), f, indent=2)

    def load(self, filepath: str):
        """โหลดตาราง"""
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            self.rpm_bins = data.get('rpm_bins', self.rpm_bins)
            self.tps_bins = data.get('tps_bins', self.tps_bins)
            
            cells_data = data.get('cells', [])
            for i, row_data in enumerate(cells_data):
                if i < len(self.cells):
                    for j, cell_data in enumerate(row_data):
                        if j < len(self.cells[i]):
                            cell = self.cells[i][j]
                            cell.timing_advance = cell_data.get('timing_advance', cell.timing_advance)
                            cell.learned_timing = cell_data.get('learned_timing', cell.learned_timing)
                            cell.knock_count = cell_data.get('knock_count', 0)
        except Exception as e:
            print(f"Error loading ignition table: {e}")

    def print_table(self, title: str = "Ignition Table"):
        """พิมพ์ตาราง"""
        print(f"\n{'='*70}")
        print(f"  {title}")
        print(f"{'='*70}")
        
        header = "RPM \\ TPS: " + "  ".join([f"{t:>5}" for t in self.tps_bins])
        print(header)
        print("-" * 70)
        
        for i, rpm in enumerate(self.rpm_bins):
            row = self.cells[i]
            values = [f"{c.timing_advance:>5.1f}" for c in row]
            print(f"{rpm:>4}: " + "  ".join(values))
        
        print("=" * 70)

# ============================================================================
# Autotune Controller
# ============================================================================
class AutotuneController:
    """ตัวควบคุม Autotune"""

    def __init__(self):
        self.fuel_table = FuelTable()
        self.ignition_table = IgnitionTable()
        self.session: Optional[TuningSession] = None
        self.is_active = False
        self.learning_rate = 0.1
        self.min_confidence = 50

    def start_session(self) -> str:
        """เริ่มเซสชั่น"""
        session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session = TuningSession(
            session_id=session_id,
            start_time=datetime.now().isoformat()
        )
        self.is_active = True
        return session_id

    def end_session(self):
        """จบเซสชั่น"""
        if self.session:
            self.session.end_time = datetime.now().isoformat()
        self.is_active = False

    def process_reading(self, rpm: int, tps: int, afr: float, 
                        knock: bool = False, battery: float = 13.5):
        """ประมวลผลข้อมูลอ่านค่า"""
        if not self.is_active:
            return
        
        # อัพเดท fuel table
        self.fuel_table.update_cell(rpm, tps, afr)
        
        # อัพเดท ignition table
        self.ignition_table.update_timing(rpm, tps, knock)
        
        # อัพเดท session
        if self.session:
            self.session.total_samples += 1
            
            # อัพเดท range
            curr_rpm_min, curr_rpm_max = self.session.rpm_range
            curr_tps_min, curr_tps_max = self.session.tps_range
            
            self.session.rpm_range = (
                min(curr_rpm_min, rpm) if curr_rpm_min > 0 else rpm,
                max(curr_rpm_max, rpm)
            )
            self.session.tps_range = (
                min(curr_tps_min, tps) if curr_tps_min > 0 else tps,
                max(curr_tps_max, tps)
            )

    def get_fuel_correction(self, rpm: int, tps: int) -> float:
        """ดึงค่า fuel correction"""
        return self.fuel_table.get_correction(rpm, tps)

    def get_ignition_timing(self, rpm: int, tps: int) -> float:
        """ดึงค่า ignition timing"""
        return self.ignition_table.get_timing(rpm, tps)

    def get_recommended_afr(self, rpm: int, tps: int) -> float:
        """ดึงค่า AFR ที่แนะนำ"""
        return self.fuel_table.interpolate_afr(rpm, tps)

    def save_tables(self, directory: str = "~/ecu-tunes"):
        """บันทึกตาราง"""
        import os
        dir_path = os.path.expanduser(directory)
        os.makedirs(dir_path, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.fuel_table.save(os.path.join(dir_path, f"fuel_table_{timestamp}.json"))
        self.ignition_table.save(os.path.join(dir_path, f"ignition_table_{timestamp}.json"))
        
        if self.session:
            session_file = os.path.join(dir_path, f"session_{self.session.session_id}.json")
            with open(session_file, 'w') as f:
                json.dump({
                    'session_id': self.session.session_id,
                    'start_time': self.session.start_time,
                    'end_time': self.session.end_time,
                    'rpm_range': self.session.rpm_range,
                    'tps_range': self.session.tps_range,
                    'total_samples': self.session.total_samples
                }, f, indent=2)

    def load_tables(self, fuel_file: str, ignition_file: str):
        """โหลดตาราง"""
        self.fuel_table.load(fuel_file)
        self.ignition_table.load(ignition_file)

    def generate_report(self) -> str:
        """สร้างรายงาน"""
        report = []
        report.append("=" * 70)
        report.append("  🔧 ECU-M Autotune Report")
        report.append("=" * 70)
        
        if self.session:
            report.append(f"\n  Session: {self.session.session_id}")
            report.append(f"  Started: {self.session.start_time}")
            if self.session.end_time:
                report.append(f"  Ended: {self.session.end_time}")
            report.append(f"  Samples: {self.session.total_samples}")
            report.append(f"  RPM Range: {self.session.rpm_range[0]} - {self.session.rpm_range[1]}")
            report.append(f"  TPS Range: {self.session.tps_range[0]} - {self.session.tps_range[1]}")
        
        report.append("")
        self.fuel_table.print_table("Fuel Table (Learned AFR)")
        report.append("")
        self.ignition_table.print_table("Ignition Table (Timing BTDC)")
        
        report.append("\n" + "=" * 70)
        
        return "\n".join(report)


# ============================================================================
# Main
# ============================================================================
def main():
    """ทดสอบโมดูล"""
    print("🔧 ECU-M Autotune Module")
    print("=" * 40)
    
    controller = AutotuneController()
    controller.start_session()
    
    # จำลองข้อมูล
    import random
    print("\n📊 Simulating data collection...")
    
    for i in range(200):
        rpm = random.randint(1000, 8000)
        tps = random.randint(10, 100)
        target_afr = controller.get_recommended_afr(rpm, tps)
        measured_afr = target_afr + random.uniform(-0.5, 0.5)
        knock = random.random() < 0.05
        
        controller.process_reading(rpm, tps, measured_afr, knock)
        
        if i % 50 == 0:
            print(f"  Processed {i} samples...")
    
    controller.end_session()
    
    # แสดงรายงาน
    print(controller.generate_report())
    
    # บันทึก
    controller.save_tables()
    print("\n💾 Tables saved to ~/ecu-tunes/")


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    main()
