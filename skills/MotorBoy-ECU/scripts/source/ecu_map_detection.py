#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Honda ECU Map Detection
เทคนิคการหา Fuel Map, Ignition Map และตารางอื่นๆ จากไฟล์ .bin
"""

from typing import List, Dict, Tuple
import struct


def find_tables(bin_data: bytes) -> List[Dict]:
    """
    หาตาราง (tables/maps) ในไฟล์ .bin
    
    เทคนิค:
    1. Fuel map signature: ค่าอยู่ใน range 0x60-0xFF
    2. Smooth transitions: ค่าเปลี่ยนแปลงแบบ smooth (ไม่กระโดด)
    3. Pattern recognition: หาลักษณะเฉพาะของตาราง
    
    Args:
        bin_data: Binary data from .bin file
    
    Returns:
        List of candidate tables with offset, score, and characteristics
    """
    candidates = []
    
    # Scan through data in 16-byte steps
    for offset in range(0, len(bin_data) - 256, 16):
        chunk = bin_data[offset:offset+256]
        
        # Convert to list of values
        vals = list(chunk)
        
        # Check 1: Values in fuel map range (0x60-0xFF)
        # Fuel maps typically have values between 96-255 (0x60-0xFF)
        in_range = all(0x60 <= v <= 0xFF for v in vals)
        
        if not in_range:
            continue
        
        # Check 2: Measure "smoothness"
        # Real fuel maps change smoothly between adjacent cells
        # Random data will have large jumps
        diffs = [abs(vals[i] - vals[i-1]) for i in range(1, 256)]
        avg_diff = sum(diffs) / len(diffs)
        smooth = avg_diff < 15  # Average diff < 15
        
        if not smooth:
            continue
        
        # Calculate score (higher = more likely to be a real map)
        score = 256 - sum(diffs) / 256
        
        # Calculate average value
        avg_value = sum(vals) / 256
        
        candidates.append({
            'offset': offset,
            'offset_hex': hex(offset),
            'avg': avg_value,
            'score': score,
            'smoothness': avg_diff,
            'size': 256,
            'type': 'potential_fuel_map'
        })
    
    # Sort by score (highest first)
    return sorted(candidates, key=lambda x: x['score'], reverse=True)


def find_ignition_map(bin_data: bytes) -> List[Dict]:
    """
    หา Ignition Timing Map
    
    เทคนิค:
    - Ignition maps มีค่าต่ำกว่า fuel maps (typically 0-60)
    - ค่าเป็นองศา BTDC (Before Top Dead Center)
    - Smooth transitions เช่นกัน
    """
    candidates = []
    
    for offset in range(0, len(bin_data) - 256, 16):
        chunk = bin_data[offset:offset+256]
        vals = list(chunk)
        
        # Ignition timing typically 0-60 (degrees BTDC)
        in_range = all(0 <= v <= 60 for v in vals)
        
        if not in_range:
            continue
        
        # Check smoothness
        diffs = [abs(vals[i] - vals[i-1]) for i in range(1, 256)]
        avg_diff = sum(diffs) / len(diffs)
        smooth = avg_diff < 10  # Ignition maps are very smooth
        
        if not smooth:
            continue
        
        score = 256 - sum(diffs) / 256
        avg_value = sum(vals) / 256
        
        candidates.append({
            'offset': offset,
            'offset_hex': hex(offset),
            'avg': avg_value,
            'score': score,
            'smoothness': avg_diff,
            'size': 256,
            'type': 'potential_ignition_map'
        })
    
    return sorted(candidates, key=lambda x: x['score'], reverse=True)


def find_ve_table(bin_data: bytes) -> List[Dict]:
    """
    หา Volumetric Efficiency (VE) Table
    
    เทคนิค:
    - VE values typically 0-255 (representing 0-100%)
    - Often has a characteristic "hill" shape
    - Low at low RPM/high load, peaks at mid-range
    """
    candidates = []
    
    for offset in range(0, len(bin_data) - 256, 16):
        chunk = bin_data[offset:offset+256]
        vals = list(chunk)
        
        # VE typically uses full 0-255 range
        min_val = min(vals)
        max_val = max(vals)
        range_used = max_val - min_val
        
        # Should use most of the range
        if range_used < 150:
            continue
        
        # Check for characteristic "hill" shape
        # (simplified: just check for variation)
        diffs = [abs(vals[i] - vals[i-1]) for i in range(1, 256)]
        avg_diff = sum(diffs) / len(diffs)
        
        # VE tables have more variation than fuel maps
        if 5 < avg_diff < 25:
            score = 100 + (range_used / 2) - avg_diff
            candidates.append({
                'offset': offset,
                'offset_hex': hex(offset),
                'avg': sum(vals) / 256,
                'score': score,
                'smoothness': avg_diff,
                'range': range_used,
                'size': 256,
                'type': 'potential_ve_table'
            })
    
    return sorted(candidates, key=lambda x: x['score'], reverse=True)


def detect_map_dimensions(bin_data: bytes, offset: int) -> Dict:
    """
    พยายามหา dimensions ของ map (RPM x Load)
    
    Returns:
        Dict with possible dimensions (8x8, 12x12, 16x16, etc.)
    """
    chunk = bin_data[offset:offset+256]
    vals = list(chunk)
    
    # Try common map sizes
    possible_sizes = [
        (8, 8),    # 64 bytes
        (12, 12),  # 144 bytes
        (16, 16),  # 256 bytes
        (8, 12),   # 96 bytes
        (12, 8),   # 96 bytes
        (16, 8),   # 128 bytes
        (8, 16),   # 128 bytes
    ]
    
    results = []
    
    for rows, cols in possible_sizes:
        size = rows * cols
        if size > 256:
            continue
        
        test_vals = vals[:size]
        
        # Check smoothness in both dimensions
        row_smooth = []
        col_smooth = []
        
        # Check rows
        for r in range(rows):
            row_vals = test_vals[r*cols:(r+1)*cols]
            diffs = [abs(row_vals[i] - row_vals[i-1]) for i in range(1, len(row_vals))]
            if diffs:
                row_smooth.append(sum(diffs) / len(diffs))
        
        # Check columns
        for c in range(cols):
            col_vals = [test_vals[r*cols + c] for r in range(rows)]
            diffs = [abs(col_vals[i] - col_vals[i-1]) for i in range(1, len(col_vals))]
            if diffs:
                col_smooth.append(sum(diffs) / len(diffs))
        
        avg_row_smooth = sum(row_smooth) / len(row_smooth) if row_smooth else 999
        avg_col_smooth = sum(col_smooth) / len(col_smooth) if col_smooth else 999
        
        results.append({
            'rows': rows,
            'cols': cols,
            'row_smoothness': avg_row_smooth,
            'col_smoothness': avg_col_smooth,
            'score': 100 - (avg_row_smooth + avg_col_smooth)
        })
    
    # Return best match
    return max(results, key=lambda x: x['score']) if results else None


def visualize_map(bin_data: bytes, offset: int, rows: int = 16, cols: int = 16) -> str:
    """
    แสดงผล map เป็น text visualization
    
    Returns:
        String representation of the map
    """
    chunk = bin_data[offset:offset+(rows*cols)]
    vals = list(chunk)
    
    output = []
    output.append(f"Map at {hex(offset)} ({rows}x{cols}):")
    output.append("-" * (cols * 4 + 10))
    
    for r in range(rows):
        row_vals = vals[r*cols:(r+1)*cols]
        row_str = " | ".join(f"{v:3d}" for v in row_vals)
        output.append(f"Row {r:2d}: {row_str}")
    
    return "\n".join(output)


def export_map_to_csv(bin_data: bytes, offset: int, rows: int = 16, cols: int = 16, 
                      output_path: str = None) -> str:
    """
    Export map to CSV format
    
    Returns:
        CSV content as string
    """
    chunk = bin_data[offset:offset+(rows*cols)]
    vals = list(chunk)
    
    csv_lines = []
    csv_lines.append(f"# Map extracted from {hex(offset)}")
    csv_lines.append(f"# Dimensions: {rows}x{cols}")
    csv_lines.append("")
    
    # Column headers
    headers = ["Load\\RPM"] + [f"{i}" for i in range(cols)]
    csv_lines.append(",".join(headers))
    
    # Data rows
    for r in range(rows):
        row_vals = vals[r*cols:(r+1)*cols]
        row_str = f"{r}," + ",".join(str(v) for v in row_vals)
        csv_lines.append(row_str)
    
    csv_content = "\n".join(csv_lines)
    
    if output_path:
        with open(output_path, 'w') as f:
            f.write(csv_content)
        print(f"✅ Exported to: {output_path}")
    
    return csv_content


def analyze_bin_file(bin_path: str) -> Dict:
    """
    วิเคราะห์ไฟล์ .bin แบบครบถ้วน
    
    Returns:
        Dict with all detected maps and tables
    """
    with open(bin_path, 'rb') as f:
        bin_data = f.read()
    
    print(f"📊 Analyzing: {bin_path}")
    print(f"   File size: {len(bin_data)} bytes")
    print()
    
    results = {
        'file': bin_path,
        'size': len(bin_data),
        'fuel_maps': [],
        'ignition_maps': [],
        've_tables': [],
        'checksum_location': None
    }
    
    # Find fuel maps
    print("🔍 Searching for fuel maps...")
    fuel_maps = find_tables(bin_data)
    results['fuel_maps'] = fuel_maps[:10]  # Top 10
    
    if fuel_maps:
        print(f"   ✅ Found {len(fuel_maps)} potential fuel maps")
        print(f"   Best candidate: {fuel_maps[0]['offset_hex']} (score: {fuel_maps[0]['score']:.1f})")
    else:
        print("   ❌ No fuel maps found")
    print()
    
    # Find ignition maps
    print("🔍 Searching for ignition maps...")
    ignition_maps = find_ignition_map(bin_data)
    results['ignition_maps'] = ignition_maps[:10]
    
    if ignition_maps:
        print(f"   ✅ Found {len(ignition_maps)} potential ignition maps")
        print(f"   Best candidate: {ignition_maps[0]['offset_hex']} (score: {ignition_maps[0]['score']:.1f})")
    else:
        print("   ❌ No ignition maps found")
    print()
    
    # Find VE tables
    print("🔍 Searching for VE tables...")
    ve_tables = find_ve_table(bin_data)
    results['ve_tables'] = ve_tables[:10]
    
    if ve_tables:
        print(f"   ✅ Found {len(ve_tables)} potential VE tables")
        print(f"   Best candidate: {ve_tables[0]['offset_hex']} (score: {ve_tables[0]['score']:.1f})")
    else:
        print("   ❌ No VE tables found")
    print()
    
    return results


def main():
    """Test Map Detection"""
    print("=" * 70)
    print("🗺️  Honda ECU Map Detection - Test")
    print("=" * 70)
    
    # Test with sample data (simulate a fuel map)
    print("\n[Test 1] Simulated Fuel Map...")
    
    # Create test data with a smooth fuel map
    test_map = []
    for i in range(256):
        # Create a smooth "hill" pattern
        row = i // 16
        col = i % 16
        value = 128 + 50 * (1 - ((row-8)**2 + (col-8)**2) / 128)
        test_map.append(int(max(96, min(255, value))))
    
    # Add some noise before and after
    bin_data = bytes([0x00] * 1024 + test_map + [0xFF] * 1024)
    
    # Find tables
    candidates = find_tables(bin_data)
    
    if candidates:
        print(f"   ✅ Found {len(candidates)} candidates")
        best = candidates[0]
        print(f"   Best match:")
        print(f"     Offset: {best['offset_hex']}")
        print(f"     Score: {best['score']:.1f}")
        print(f"     Avg Value: {best['avg']:.1f}")
        print(f"     Smoothness: {best['smoothness']:.2f}")
        
        # Visualize
        print("\n" + visualize_map(bin_data, best['offset']))
        
        # Export to CSV
        csv_content = export_map_to_csv(bin_data, best['offset'], 
                                        output_path='/tmp/test_map.csv')
    else:
        print("   ❌ No maps found")
    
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
