#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Honda ECU Database with Embedded XDF Definitions
ฐานข้อมูล ECU พร้อม table definitions ฝังในตัว - ไม่ต้องใช้ไฟล์ .xdf แยก
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional


# === ECU DATABASE WITH EMBEDDED XDF DEFINITIONS ===
ECU_DATABASE = [
    {
        "id": 1,
        "model": "CBR150R",
        "year_start": 2019,
        "year_end": 2021,
        "part_number": "38770-K1M-T01",
        "mcu": "R8C",
        "flash_size_kb": 64,
        "memory_offset": 0x8000,
        "checksum_offset": 0x0000,
        "protocol": "KWP2000",
        "vendor": "Keihin",
        "verified": True,
        
        # Embedded XDF Definitions - Table Definitions ฝังใน database
        "tables": [
            {
                "name": "Fuel MAP",
                "address": 0x1A00,
                "absolute_address": 0x9A00,  # memory_offset + address
                "rows": 16,
                "cols": 16,
                "factor": 0.1,
                "offset": 0.0,
                "unit": "ms",
                "axis_x": "RPM",
                "axis_y": "TPS",
                "min_value": 0.0,
                "max_value": 25.5,
                "description": "Fuel injection duration (milliseconds)"
            },
            {
                "name": "Ignition MAP",
                "address": 0x1B00,
                "absolute_address": 0x9B00,
                "rows": 16,
                "cols": 16,
                "factor": 0.5,
                "offset": 0.0,
                "unit": "°BTDC",
                "axis_x": "RPM",
                "axis_y": "TPS",
                "min_value": 0.0,
                "max_value": 127.5,
                "description": "Ignition timing advance (degrees Before Top Dead Center)"
            },
            {
                "name": "AFR Target",
                "address": 0x1C00,
                "absolute_address": 0x9C00,
                "rows": 16,
                "cols": 16,
                "factor": 0.1,
                "offset": 0.0,
                "unit": "AFR",
                "axis_x": "RPM",
                "axis_y": "TPS",
                "min_value": 0.0,
                "max_value": 25.5,
                "description": "Target Air-Fuel Ratio"
            },
            {
                "name": "Idle Speed Target",
                "address": 0x1D00,
                "absolute_address": 0x9D00,
                "rows": 8,
                "cols": 8,
                "factor": 1.0,
                "offset": 0.0,
                "unit": "rpm",
                "axis_x": "Gear",
                "axis_y": "Engine Temp",
                "min_value": 0,
                "max_value": 255,
                "description": "Target idle speed by gear and temperature"
            }
        ],
        
        # Axis Definitions
        "axes": {
            "RPM": {
                "name": "Engine Speed",
                "unit": "rpm",
                "values": [1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500,
                          5000, 5500, 6000, 6500, 7000, 7500, 8000, 8500]
            },
            "TPS": {
                "name": "Throttle Position",
                "unit": "%",
                "values": [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
            },
            "Gear": {
                "name": "Gear Position",
                "unit": "",
                "values": ["N", "1", "2", "3", "4", "5", "6"]
            },
            "Engine Temp": {
                "name": "Engine Temperature",
                "unit": "°C",
                "values": [20, 40, 60, 80, 100, 120]
            }
        }
    },
    
    {
        "id": 2,
        "model": "Wave 110i",
        "year_start": 2016,
        "year_end": 2023,
        "part_number": "38770-K58-TC2",
        "mcu": "R8C",
        "flash_size_kb": 64,
        "memory_offset": 0x8000,
        "checksum_offset": 0x0000,
        "protocol": "KWP2000",
        "vendor": "Keihin",
        "verified": True,
        
        "tables": [
            {
                "name": "Fuel MAP",
                "address": 0x1800,
                "absolute_address": 0x9800,
                "rows": 16,
                "cols": 16,
                "factor": 0.1,
                "offset": 0.0,
                "unit": "ms",
                "axis_x": "RPM",
                "axis_y": "TPS",
                "min_value": 0.0,
                "max_value": 25.5,
                "description": "Fuel injection duration"
            },
            {
                "name": "Ignition MAP",
                "address": 0x1900,
                "absolute_address": 0x9900,
                "rows": 16,
                "cols": 16,
                "factor": 0.5,
                "offset": 0.0,
                "unit": "°BTDC",
                "axis_x": "RPM",
                "axis_y": "TPS",
                "min_value": 0.0,
                "max_value": 127.5,
                "description": "Ignition timing"
            }
        ],
        
        "axes": {
            "RPM": {
                "name": "Engine Speed",
                "unit": "rpm",
                "values": [1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500,
                          5000, 5500, 6000, 6500, 7000, 7500, 8000, 8500]
            },
            "TPS": {
                "name": "Throttle Position",
                "unit": "%",
                "values": [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
            }
        }
    },
    
    {
        "id": 3,
        "model": "PCX 150",
        "year_start": 2018,
        "year_end": 2023,
        "part_number": "30400-K93-N01",
        "mcu": "SPC560",
        "flash_size_kb": 256,
        "memory_offset": 0x0000,
        "checksum_offset": 0x3FFF8,
        "protocol": "KWP2000",
        "vendor": "Shindengen",
        "verified": True,
        
        "tables": [
            {
                "name": "Fuel MAP",
                "address": 0x10000,
                "absolute_address": 0x10000,
                "rows": 16,
                "cols": 16,
                "factor": 0.1,
                "offset": 0.0,
                "unit": "ms",
                "axis_x": "RPM",
                "axis_y": "TPS",
                "min_value": 0.0,
                "max_value": 25.5,
                "description": "Fuel injection duration"
            },
            {
                "name": "Ignition MAP",
                "address": 0x11000,
                "absolute_address": 0x11000,
                "rows": 16,
                "cols": 16,
                "factor": 0.5,
                "offset": 0.0,
                "unit": "°BTDC",
                "axis_x": "RPM",
                "axis_y": "TPS",
                "min_value": 0.0,
                "max_value": 127.5,
                "description": "Ignition timing"
            },
            {
                "name": "Idle Control",
                "address": 0x12000,
                "absolute_address": 0x12000,
                "rows": 8,
                "cols": 8,
                "factor": 1.0,
                "offset": 0.0,
                "unit": "steps",
                "axis_x": "Gear",
                "axis_y": "Engine Temp",
                "min_value": 0,
                "max_value": 255,
                "description": "Idle air control valve position"
            }
        ],
        
        "axes": {
            "RPM": {
                "name": "Engine Speed",
                "unit": "rpm",
                "values": [1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500,
                          5000, 5500, 6000, 6500, 7000, 7500, 8000, 8500]
            },
            "TPS": {
                "name": "Throttle Position",
                "unit": "%",
                "values": [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
            }
        }
    }
]


class ECUXDFDatabase:
    """ECU Database with Embedded XDF Definitions"""
    
    def __init__(self, database=None):
        self.database = database or ECU_DATABASE
        self.part_to_ecu = {ecu['part_number']: ecu for ecu in self.database}
        self.model_to_ecu = {}
        
        # Build model index
        for ecu in self.database:
            model_key = f"{ecu['model']}_{ecu['year_start']}"
            self.model_to_ecu[model_key] = ecu
    
    def find_by_part_number(self, part_number: str) -> Optional[Dict]:
        """Find ECU by part number"""
        return self.part_to_ecu.get(part_number)
    
    def find_by_model(self, model: str, year: int = None) -> Optional[Dict]:
        """Find ECU by model and year"""
        if year:
            key = f"{model}_{year}"
            return self.model_to_ecu.get(key)
        
        # Find best match
        matches = [ecu for ecu in self.database 
                  if ecu['model'].lower() == model.lower()]
        return matches[0] if matches else None
    
    def get_tables(self, part_number: str) -> List[Dict]:
        """Get table definitions for ECU"""
        ecu = self.find_by_part_number(part_number)
        return ecu.get('tables', []) if ecu else []
    
    def get_axes(self, part_number: str) -> Dict:
        """Get axis definitions for ECU"""
        ecu = self.find_by_part_number(part_number)
        return ecu.get('axes', {}) if ecu else {}
    
    def parse_table(self, bin_data: bytes, part_number: str, table_name: str) -> Optional[Dict]:
        """
        Parse table from binary data using embedded definitions
        
        Args:
            bin_data: Binary data from .bin file
            part_number: ECU part number
            table_name: Name of table to parse
        
        Returns:
            Dict with parsed table data
        """
        ecu = self.find_by_part_number(part_number)
        if not ecu:
            return None
        
        # Find table definition
        table_def = None
        for table in ecu.get('tables', []):
            if table['name'].lower() == table_name.lower():
                table_def = table
                break
        
        if not table_def:
            return None
        
        # Get absolute address
        absolute_address = table_def.get('absolute_address')
        if not absolute_address:
            # Calculate from memory_offset + address
            absolute_address = ecu['memory_offset'] + table_def['address']
        
        # Extract table data
        rows = table_def['rows']
        cols = table_def['cols']
        size = rows * cols
        
        if absolute_address + size > len(bin_data):
            return None
        
        raw_data = bin_data[absolute_address:absolute_address+size]
        
        # Parse values
        values = []
        for i in range(rows):
            row = []
            for j in range(cols):
                raw_value = raw_data[i * cols + j]
                scaled_value = raw_value * table_def['factor'] + table_def['offset']
                row.append(scaled_value)
            values.append(row)
        
        # Get axis labels
        axis_x = table_def.get('axis_x')
        axis_y = table_def.get('axis_y')
        axes = ecu.get('axes', {})
        
        return {
            'name': table_def['name'],
            'address': hex(absolute_address),
            'rows': rows,
            'cols': cols,
            'unit': table_def['unit'],
            'axis_x': axis_x,
            'axis_y': axis_y,
            'x_labels': axes.get(axis_x, {}).get('values', list(range(cols))),
            'y_labels': axes.get(axis_y, {}).get('values', list(range(rows))),
            'values': values,
            'description': table_def.get('description', '')
        }
    
    def export_table_to_csv(self, bin_data: bytes, part_number: str, 
                            table_name: str, output_path: str = None) -> str:
        """Export table to CSV"""
        table = self.parse_table(bin_data, part_number, table_name)
        
        if not table:
            return "Error: Table not found"
        
        csv_lines = []
        csv_lines.append(f"# {table['name']}")
        csv_lines.append(f"# Address: {table['address']}")
        csv_lines.append(f"# Unit: {table['unit']}")
        csv_lines.append(f"# Description: {table['description']}")
        csv_lines.append("")
        
        # Header row
        header = [table['axis_y'] or "Y\\X"] + [str(x) for x in table['x_labels']]
        csv_lines.append(",".join(header))
        
        # Data rows
        for i, row in enumerate(table['values']):
            y_label = table['y_labels'][i] if i < len(table['y_labels']) else i
            row_str = [str(y_label)] + [f"{v:.2f}" for v in row]
            csv_lines.append(",".join(row_str))
        
        csv_content = "\n".join(csv_lines)
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(csv_content)
            print(f"✅ Exported to: {output_path}")
        
        return csv_content
    
    def get_all_ecus(self) -> List[Dict]:
        """Get all ECU definitions"""
        return self.database
    
    def get_statistics(self) -> Dict:
        """Get database statistics"""
        total_tables = sum(len(ecu.get('tables', [])) for ecu in self.database)
        total_axes = sum(len(ecu.get('axes', {})) for ecu in self.database)
        
        return {
            'total_ecus': len(self.database),
            'total_tables': total_tables,
            'total_axes': total_axes,
            'verified': sum(1 for ecu in self.database if ecu.get('verified', False))
        }


def main():
    """Test ECU XDF Database"""
    print("=" * 70)
    print("📊 ECU XDF Database - Test")
    print("=" * 70)
    
    # Create database
    db = ECUXDFDatabase()
    
    # Test 1: Find by Part Number
    print("\n[Test 1] Find by Part Number...")
    test_parts = [
        "38770-K1M-T01",
        "38770-K58-TC2",
        "30400-K93-N01"
    ]
    
    for part in test_parts:
        ecu = db.find_by_part_number(part)
        if ecu:
            print(f"\n  ✅ {part}:")
            print(f"     Model: {ecu['model']} ({ecu['year_start']}-{ecu['year_end']})")
            print(f"     MCU: {ecu['mcu']}")
            print(f"     Tables: {len(ecu.get('tables', []))}")
        else:
            print(f"  ❌ {part}: Not found")
    
    # Test 2: Get Tables
    print("\n[Test 2] Get Tables...")
    part = "38770-K1M-T01"
    tables = db.get_tables(part)
    print(f"  {part}:")
    for table in tables:
        print(f"    - {table['name']}")
        print(f"      Address: {hex(table['absolute_address'])}")
        print(f"      Size: {table['rows']}x{table['cols']}")
        print(f"      Unit: {table['unit']}")
    
    # Test 3: Parse Table (simulated data)
    print("\n[Test 3] Parse Table (Simulated)...")
    
    # Create simulated bin data
    bin_data = bytes([0x00] * 0x9A00 + [i % 256 for i in range(256)] + [0x00] * 1000)
    part = "38770-K1M-T01"
    
    table = db.parse_table(bin_data, part, "Fuel MAP")
    if table:
        print(f"  ✅ Parsed {table['name']}:")
        print(f"     Address: {table['address']}")
        print(f"     Size: {table['rows']}x{table['cols']}")
        print(f"     Unit: {table['unit']}")
        print(f"     First row: {table['values'][0][:5]}...")
    
    # Test 4: Export to CSV
    print("\n[Test 4] Export to CSV...")
    if table:
        csv_content = db.export_table_to_csv(
            bin_data, part, "Fuel MAP",
            output_path='/tmp/fuel_map.csv'
        )
        print(f"  CSV Preview:")
        for line in csv_content.split('\n')[:10]:
            print(f"    {line}")
    
    # Test 5: Statistics
    print("\n[Test 5] Database Statistics...")
    stats = db.get_statistics()
    print(f"  Total ECUs: {stats['total_ecus']}")
    print(f"  Total Tables: {stats['total_tables']}")
    print(f"  Total Axes: {stats['total_axes']}")
    print(f"  Verified: {stats['verified']}")
    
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
