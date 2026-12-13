#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OBD2 Live Data & ECU Diagnostic Skill
อ่านข้อมูล Real-time, DTC, ECU Identify, และ Data Logging
"""

import os
import time
import json
import threading
from datetime import datetime
from collections import deque

# OBD2 PIDs (Standard + Honda Specific)
OBD2_PIDS = {
    # Standard OBD2 PIDs
    "0100": {"name": "Supported PIDs", "unit": ""},
    "0101": {"name": "Monitor Status", "unit": ""},
    "0104": {"name": "Calculated Engine Load", "unit": "%"},
    "0105": {"name": "Engine Coolant Temperature", "unit": "°C", "formula": "A-40"},
    "0106": {"name": "Fuel Trim Short Term Bank 1", "unit": "%", "formula": "(A-128)*100/128"},
    "0107": {"name": "Fuel Trim Long Term Bank 1", "unit": "%", "formula": "(A-128)*100/128"},
    "010C": {"name": "Engine RPM", "unit": "rpm", "formula": "(A*256+B)/4"},
    "010D": {"name": "Vehicle Speed", "unit": "km/h", "formula": "A"},
    "010F": {"name": "Intake Air Temperature", "unit": "°C", "formula": "A-40"},
    "0110": {"name": "MAF Air Flow Rate", "unit": "g/s", "formula": "(A*256+B)/100"},
    "0111": {"name": "Throttle Position", "unit": "%", "formula": "A*100/255"},
    "0113": {"name": "O2 Sensor 2 Voltage", "unit": "V", "formula": "A*0.02"},
    "011C": {"name": "OBD Standards Compliance", "unit": ""},
    "011F": {"name": "Warm-ups Since Codes Cleared", "unit": ""},
    "0121": {"name": "Distance Traveled with Codes Cleared", "unit": "km"},
    "012F": {"name": "Fuel Level Input", "unit": "%", "formula": "A*100/255"},
    "0131": {"name": "Distance Traveled since Codes Cleared", "unit": "km"},
    "0133": {"name": "O2 Sensor 1 Bank 1", "unit": "V"},
    "0134": {"name": "O2 Sensor 2 Bank 1", "unit": "V"},
    "013C": {"name": "Catalyst Temperature Bank 1 Sensor 1", "unit": "°C"},
    "0142": {"name": "Control Module Voltage", "unit": "V", "formula": "(A*256+B)/1000"},
    "0146": {"name": "Ambient Air Temperature", "unit": "°C", "formula": "A-40"},
    "0151": {"name": "Absolute Barometric Pressure", "unit": "kPa", "formula": "A"},
    "015C": {"name": "Engine Oil Temperature", "unit": "°C", "formula": "A-40"},
    "015F": {"name": "Engine Fuel Rate", "unit": "L/h", "formula": "(A*256+B)*0.05"},
    
    # Honda Specific PIDs (KWP2000)
    "2101": {"name": "Engine Load (Honda)", "unit": "%"},
    "2102": {"name": "Engine Coolant Temp (Honda)", "unit": "°C"},
    "2103": {"name": "Intake Air Temp (Honda)", "unit": "°C"},
    "2104": {"name": "Throttle Position (Honda)", "unit": "%"},
    "2105": {"name": "Injector Pulse Width", "unit": "ms"},
    "2106": {"name": "Ignition Timing Advance", "unit": "°BTDC"},
    "2107": {"name": "Idle Air Control", "unit": "%"},
    "2110": {"name": "O2 Sensor 1 Bank 1", "unit": "mV"},
    "2111": {"name": "O2 Sensor 2 Bank 1", "unit": "mV"},
    "2114": {"name": "Vehicle Speed (Honda)", "unit": "km/h"},
    "2122": {"name": "Engine RPM (Honda)", "unit": "rpm"},
    "2135": {"name": "Atmospheric Pressure", "unit": "kPa"},
    "2136": {"name": "Fuel Tank Pressure", "unit": "kPa"},
    "2137": {"name": "Fuel Pressure", "unit": "kPa"},
    "2170": {"name": "Accelerator Pedal Position", "unit": "%"},
    "218C": {"name": "Engine Oil Temp (Honda)", "unit": "°C"},
    "2198": {"name": "Battery Voltage (Honda)", "unit": "V"},
    "21A0": {"name": "Fuel Trim Bank 1", "unit": "%"},
    "21B1": {"name": "Fuel Trim Bank 2", "unit": "%"},
    "21C2": {"name": "VTEC Solenoid", "unit": ""},
    "21D0": {"name": "EVAP Purge Control", "unit": "%"},
    "21E0": {"name": "Idle Speed Control", "unit": "rpm"},
}

# DTC Code Categories
DTC_CATEGORIES = {
    "P0": "Powertrain (Generic)",
    "P1": "Powertrain (Manufacturer Specific)",
    "P2": "Powertrain (Generic)",
    "P3": "Powertrain (Manufacturer Specific)",
    "C0": "Chassis",
    "C1": "Chassis",
    "B0": "Body",
    "B1": "Body",
    "U0": "Network",
    "U1": "Network",
}


class OBD2DiagnosticSkill:
    """Skill: OBD2 Live Data, DTC, ECU ID, Data Logging"""
    
    def __init__(self, serial_conn=None, log_dir=None):
        self.serial_conn = serial_conn
        self.log_dir = log_dir or os.path.expanduser("~/เอกสาร/honda-ecu-database/logs")
        os.makedirs(self.log_dir, exist_ok=True)
        
        # Live data buffers
        self.live_data = {}
        self.data_buffers = {pid: deque(maxlen=100) for pid in OBD2_PIDS}
        
        # Logging
        self.logging = False
        self.log_thread = None
        self.log_file = None
        self.log_count = 0
        
        # ECU Info
        self.ecu_info = {
            "identified": False,
            "part_number": None,
            "vehicle_model": None,
            "ecu_type": None,
            "calibration_id": None
        }
        
        # DTC Cache
        self.dtc_cache = []
        
        # Thread safety
        self._lock = threading.Lock()
    
    # ========== OBD2 Live Data ==========
    
    def read_pid(self, pid):
        """
        Read single OBD2 PID
        
        Args:
            pid: PID code (e.g., "010C" for RPM)
        
        Returns:
            dict: {"value": value, "unit": unit, "timestamp": timestamp}
        """
        if pid not in OBD2_PIDS:
            return {"error": f"Unknown PID: {pid}"}
        
        try:
            # Send OBD2 request
            response = self._send_obd2_request(pid)
            
            if response and len(response) >= 3:
                # Parse response
                value = self._parse_pid_response(pid, response)
                unit = OBD2_PIDS[pid]["unit"]
                
                result = {
                    "pid": pid,
                    "name": OBD2_PIDS[pid]["name"],
                    "value": value,
                    "unit": unit,
                    "timestamp": datetime.now().isoformat()
                }
                
                # Update live data
                with self._lock:
                    self.live_data[pid] = result
                    self.data_buffers[pid].append(result)
                
                return result
            else:
                return {"error": "Invalid response"}
                
        except Exception as e:
            return {"error": str(e)}
    
    def read_multiple_pids(self, pids):
        """Read multiple PIDs at once"""
        results = {}
        
        for pid in pids:
            results[pid] = self.read_pid(pid)
            time.sleep(0.05)  # Small delay between requests
        
        return results
    
    def get_live_data(self, pid=None):
        """Get latest live data"""
        with self._lock:
            if pid:
                return self.live_data.get(pid, None)
            else:
                return self.live_data.copy()
    
    def get_data_buffer(self, pid, count=100):
        """Get historical data buffer"""
        with self._lock:
            if pid in self.data_buffers:
                return list(self.data_buffers[pid])[-count:]
            return []
    
    def _send_obd2_request(self, pid):
        """Send OBD2 request (implement based on your protocol)"""
        if not self.serial_conn:
            return None
        
        # Example for KWP2000
        request = f"21{pid[2:]}".encode()
        
        with self._lock:
            self.serial_conn.write(request)
            time.sleep(0.1)
            response = self.serial_conn.read(10)
        
        return response if response else None
    
    def _parse_pid_response(self, pid, response):
        """Parse PID response"""
        try:
            if len(response) < 3:
                return None
            
            A = response[2] if len(response) > 2 else 0
            B = response[3] if len(response) > 3 else 0
            
            # Apply formula if exists
            if "formula" in OBD2_PIDS[pid]:
                formula = OBD2_PIDS[pid]["formula"]
                # Simple formula evaluation (in production, use safe parser)
                if formula == "A-40":
                    return A - 40
                elif formula == "(A*256+B)/4":
                    return (A * 256 + B) / 4
                elif formula == "A*100/255":
                    return A * 100 / 255
                elif formula == "(A-128)*100/128":
                    return (A - 128) * 100 / 128
                elif formula == "(A*256+B)/100":
                    return (A * 256 + B) / 100
                elif formula == "(A*256+B)/1000":
                    return (A * 256 + B) / 1000
                else:
                    return A
            else:
                return A
                
        except Exception as e:
            return None
    
    # ========== Data Logging ==========
    
    def start_logging(self, pids=None, filename=None):
        """
        Start data logging
        
        Args:
            pids: List of PIDs to log (default: common PIDs)
            filename: Log filename (default: auto-generated)
        """
        if self.logging:
            return False
        
        if pids is None:
            pids = ["010C", "0105", "0111", "010D", "0142"]  # RPM, ECT, TPS, Speed, Battery
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"obd2_log_{timestamp}.csv"
        
        self.log_file = os.path.join(self.log_dir, filename)
        
        # Write header
        with open(self.log_file, 'w') as f:
            header = "timestamp," + ",".join(pids) + "\n"
            f.write(header)
        
        self.logging = True
        self.log_thread = threading.Thread(target=self._log_loop, args=(pids,), daemon=True)
        self.log_thread.start()
        
        return True
    
    def stop_logging(self):
        """Stop data logging"""
        self.logging = False
        if self.log_thread:
            self.log_thread.join(timeout=2.0)
        self.log_count = 0
        return True
    
    def _log_loop(self, pids):
        """Logging loop"""
        interval = 0.1  # 100ms
        
        while self.logging:
            try:
                # Read all PIDs
                data = self.read_multiple_pids(pids)
                
                # Write to file
                with open(self.log_file, 'a') as f:
                    timestamp = datetime.now().isoformat()
                    values = [timestamp]
                    
                    for pid in pids:
                        if pid in data and "value" in data[pid]:
                            values.append(str(data[pid]["value"]))
                        else:
                            values.append("")
                    
                    f.write(",".join(values) + "\n")
                
                self.log_count += 1
                
            except Exception as e:
                print(f"Logging error: {e}")
            
            time.sleep(interval)
    
    def get_log_files(self):
        """Get list of log files"""
        logs = []
        
        for filename in os.listdir(self.log_dir):
            if filename.endswith('.csv'):
                filepath = os.path.join(self.log_dir, filename)
                file_size = os.path.getsize(filepath)
                file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                
                logs.append({
                    "filename": filename,
                    "path": filepath,
                    "size": file_size,
                    "date": file_time
                })
        
        return sorted(logs, key=lambda x: x["date"], reverse=True)
    
    def export_log(self, log_path, format='csv'):
        """Export log file"""
        if not os.path.exists(log_path):
            return None
        
        if format == 'csv':
            return log_path
        elif format == 'json':
            # Convert CSV to JSON
            data = []
            with open(log_path, 'r') as f:
                lines = f.readlines()
                headers = lines[0].strip().split(',')
                
                for line in lines[1:]:
                    values = line.strip().split(',')
                    record = dict(zip(headers, values))
                    data.append(record)
            
            json_path = log_path.replace('.csv', '.json')
            with open(json_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            return json_path
    
    # ========== ECU Identification ==========
    
    def identify_ecu(self):
        """
        Identify ECU (Part Number, Vehicle Model, etc.)
        
        Returns:
            dict: ECU identification info
        """
        print("🔍 Identifying ECU...")
        
        try:
            # Read calibration ID (Honda specific)
            cal_id_response = self._send_obd2_request("2100")
            
            # Read part number
            part_response = self._send_obd2_request("21FF")
            
            # Read ECU type
            type_response = self._send_obd2_request("21FE")
            
            # Parse responses
            if cal_id_response:
                cal_id = ''.join(f'{b:02X}' for b in cal_id_response)
                self.ecu_info["calibration_id"] = cal_id
            
            if part_response:
                part_number = ''.join(chr(b) for b in part_response[2:] if 32 <= b <= 126)
                self.ecu_info["part_number"] = part_number.strip()
            
            if type_response:
                ecu_type = ''.join(f'{b:02X}' for b in type_response[2:6])
                self.ecu_info["ecu_type"] = ecu_type
            
            # Match with database
            vehicle_model = self._match_vehicle_model(self.ecu_info["part_number"])
            self.ecu_info["vehicle_model"] = vehicle_model
            
            self.ecu_info["identified"] = True
            self.ecu_info["timestamp"] = datetime.now().isoformat()
            
            print(f"✅ ECU Identified: {self.ecu_info['part_number']}")
            print(f"   Vehicle: {self.ecu_info['vehicle_model']}")
            print(f"   Calibration: {self.ecu_info['calibration_id']}")
            
            return self.ecu_info
            
        except Exception as e:
            print(f"❌ ECU Identification failed: {e}")
            return {"error": str(e)}
    
    def _match_vehicle_model(self, part_number):
        """Match part number with vehicle model"""
        if not part_number:
            return "Unknown"
        
        # Simple matching (in production, use full database)
        part_map = {
            "K58": "Wave 110i (2016-2023)",
            "K93": "PCX 150 / Scoopy i (2018-2023)",
            "K26": "MSX125 / Grom (2013-2020)",
            "KPP": "CBR150R (2010-2014)",
            "KWW": "Wave 110 (2011-2012)",
            "MEE": "PCX 150 (2018-2023)",
            "MFL": "Forza 350 / X-ADV 750 (2021-2023)",
            "NL3": "Africa Twin CRF1100L (2020-2023)",
        }
        
        for prefix, model in part_map.items():
            if prefix in part_number:
                return model
        
        return "Unknown"
    
    # ========== DTC (Diagnostic Trouble Codes) ==========
    
    def read_dtc(self):
        """
        Read Diagnostic Trouble Codes
        
        Returns:
            list: List of DTC codes
        """
        print("🔍 Reading DTC...")
        
        try:
            # Send mode 03 (Read DTC)
            response = self._send_obd2_request("03")
            
            if response and len(response) >= 3:
                dtcs = []
                
                # Parse DTCs
                for i in range(1, len(response), 2):
                    if i + 1 < len(response):
                        A = response[i]
                        B = response[i + 1]
                        
                        if A != 0 and B != 0:
                            # Convert to DTC format
                            dtc_type = (A >> 6) & 0x03
                            dtc_system = (A >> 4) & 0x03
                            dtc_code = ((A & 0x0F) << 8) | B
                            
                            dtc_prefix = ['P', 'C', 'B', 'U'][dtc_type]
                            dtc_full = f"{dtc_prefix}{dtc_system}{dtc_code:04d}"
                            
                            dtcs.append({
                                "code": dtc_full,
                                "category": DTC_CATEGORIES.get(f"{dtc_prefix}{dtc_system}", "Unknown"),
                                "description": self._get_dtc_description(dtc_full)
                            })
                
                self.dtc_cache = dtcs
                print(f"✅ Found {len(dtcs)} DTC(s)")
                
                return dtcs
            else:
                print("✅ No DTC found")
                return []
                
        except Exception as e:
            print(f"❌ DTC read failed: {e}")
            return []
    
    def clear_dtc(self):
        """
        Clear Diagnostic Trouble Codes
        
        Returns:
            bool: True if successful
        """
        print("🗑️ Clearing DTC...")
        
        try:
            # Send mode 04 (Clear DTC)
            request = b'\x04'
            
            with self._lock:
                self.serial_conn.write(request)
                time.sleep(0.5)
                response = self.serial_conn.read(3)
            
            if response and response[0] == 0x44:
                print("✅ DTC cleared")
                self.dtc_cache = []
                return True
            else:
                print("❌ Failed to clear DTC")
                return False
                
        except Exception as e:
            print(f"❌ DTC clear failed: {e}")
            return False
    
    def get_dtc_description(self, code=None):
        """Get DTC description"""
        if code is None:
            return {}
        
        descriptions = {
            "P0100": "Mass or Volume Air Flow Circuit Malfunction",
            "P0101": "Mass or Volume Air Flow Circuit Range/Performance",
            "P0102": "Mass or Volume Air Flow Circuit Low Input",
            "P0103": "Mass or Volume Air Flow Circuit High Input",
            "P0107": "Manifold Absolute Pressure/Barometric Pressure Circuit Low Input",
            "P0108": "Manifold Absolute Pressure/Barometric Pressure Circuit High Input",
            "P0111": "Intake Air Temperature Circuit Range/Performance",
            "P0112": "Intake Air Temperature Circuit Low Input",
            "P0113": "Intake Air Temperature Circuit High Input",
            "P0117": "Engine Coolant Temperature Circuit Low Input",
            "P0118": "Engine Coolant Temperature Circuit High Input",
            "P0121": "Throttle/Pedal Position Sensor/Switch Circuit Range/Performance",
            "P0122": "Throttle/Pedal Position Sensor/Switch Circuit Low Input",
            "P0123": "Throttle/Pedal Position Sensor/Switch Circuit High Input",
            "P0131": "O2 Sensor Circuit Low Voltage Bank 1 Sensor 1",
            "P0132": "O2 Sensor Circuit High Voltage Bank 1 Sensor 1",
            "P0133": "O2 Sensor Circuit Slow Response Bank 1 Sensor 1",
            "P0134": "O2 Sensor Circuit No Activity Detected Bank 1 Sensor 1",
            "P0135": "O2 Sensor Heater Circuit Malfunction Bank 1 Sensor 1",
            "P0137": "O2 Sensor Circuit Low Voltage Bank 1 Sensor 2",
            "P0138": "O2 Sensor Circuit High Voltage Bank 1 Sensor 2",
            "P0141": "O2 Sensor Heater Circuit Malfunction Bank 1 Sensor 2",
            "P0171": "System Too Lean Bank 1",
            "P0172": "System Too Rich Bank 1",
            "P0300": "Random/Multiple Cylinder Misfire Detected",
            "P0301": "Cylinder 1 Misfire Detected",
            "P0302": "Cylinder 2 Misfire Detected",
            "P0303": "Cylinder 3 Misfire Detected",
            "P0304": "Cylinder 4 Misfire Detected",
            "P0325": "Knock Sensor 1 Circuit Malfunction",
            "P0335": "Crankshaft Position Sensor Circuit Malfunction",
            "P0340": "Camshaft Position Sensor Circuit Malfunction",
            "P0351": "Ignition Coil A Primary/Secondary Circuit Malfunction",
            "P0352": "Ignition Coil B Primary/Secondary Circuit Malfunction",
            "P0420": "Catalyst System Efficiency Below Threshold Bank 1",
            "P0441": "Evaporative Emission Control System Incorrect Purge Flow",
            "P0442": "Evaporative Emission Control System Leak Detected (Small Leak)",
            "P0455": "Evaporative Emission Control System Leak Detected (Gross Leak)",
            "P0505": "Idle Air Control System Malfunction",
            "P0562": "System Voltage Low",
            "P0563": "System Voltage High",
            "P0601": "Internal Control Module Memory Check Sum Error",
            "P0602": "Control Module Programming Error",
            "P0603": "Internal Control Module Keep Alive Memory Error",
            "P0604": "Internal Control Module Random Access Memory Error",
            "P0605": "Internal Control Module Read Only Memory Error",
        }
        
        return descriptions.get(code, "Unknown code")
    
    def _get_dtc_description(self, code):
        """Get DTC description (wrapper)"""
        return self.get_dtc_description(code)
    
    # ========== Statistics ==========
    
    def get_statistics(self):
        """Get diagnostic statistics"""
        return {
            "live_data_count": len(self.live_data),
            "logging": self.logging,
            "log_count": self.log_count,
            "dtc_cached": len(self.dtc_cache),
            "ecu_identified": self.ecu_info["identified"],
            "log_dir": self.log_dir
        }


def main():
    """Test OBD2 Diagnostic Skill"""
    print("=" * 70)
    print("🔧 OBD2 Diagnostic Skill - Test")
    print("=" * 70)
    
    # Create skill instance
    obd2 = OBD2DiagnosticSkill()
    
    # Test ECU Identification
    print("\n[Test 1] ECU Identification...")
    ecu_info = obd2.identify_ecu()
    print(f"  Part Number: {ecu_info.get('part_number', 'N/A')}")
    print(f"  Vehicle: {ecu_info.get('vehicle_model', 'N/A')}")
    
    # Test DTC Read
    print("\n[Test 2] DTC Read...")
    dtcs = obd2.read_dtc()
    if dtcs:
        for dtc in dtcs:
            print(f"  {dtc['code']} - {dtc['description']}")
    else:
        print("  No DTC found")
    
    # Test Live Data
    print("\n[Test 3] Live Data...")
    live_data = obd2.get_live_data()
    for pid, data in live_data.items():
        if "value" in data:
            print(f"  {data['name']}: {data['value']} {data['unit']}")
    
    # Test Statistics
    print("\n[Test 4] Statistics...")
    stats = obd2.get_statistics()
    for key, value in stats.items():
        print(f"  {key}: {value}")
    
    print("\n" + "=" * 70)
    print("✅ Test Complete!")
    print("=" * 70)


if __name__ == "__main__":
    from pathlib import Path as _gpd
    import sys as _gps
    _gd = _gpd(__file__).resolve().parent
    _gps.path[:0] = [str(_gd), str(_gd.parent)]
    from mb_gate import require_pin  # MotorBoy Studio personal-use gate
    require_pin()
    main()
