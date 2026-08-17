#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Read ECU Skill
ทักษะการอ่านข้อมูลจาก ECU
"""

import os
import time
from datetime import datetime


class ReadECUSkill:
    """Skill: Read data from ECU via FTDI"""
    
    def __init__(self, ftdi_interface=None):
        self.ftdi = ftdi_interface
        self.last_read = None
        self.read_count = 0
    
    def connect(self, vid=0x0403, pid=0x6001):
        """Connect to ECU"""
        try:
            if self.ftdi:
                self.ftdi.open(vid=vid, pid=pid)
                return True
            return False
        except Exception as e:
            print(f"Connection error: {e}")
            return False
    
    def read_ecu_data(self, address=0x0000, size=65536):
        """
        Read data from ECU
        
        Args:
            address: Start address (default: 0x0000)
            size: Number of bytes to read (default: 64KB)
        
        Returns:
            bytes: ECU data if successful, None if failed
        """
        print(f"📖 Reading ECU from 0x{address:04X} ({size} bytes)...")
        
        try:
            # Simulate reading process (replace with actual FTDI read)
            data = self._simulate_read(address, size)
            
            self.last_read = {
                "timestamp": datetime.now().isoformat(),
                "address": address,
                "size": size,
                "data": data,
                "checksum": self._calculate_checksum(data)
            }
            
            self.read_count += 1
            
            print(f"✓ Read successful: {size} bytes")
            print(f"  Checksum: 0x{self.last_read['checksum']:04X}")
            
            return data
            
        except Exception as e:
            print(f"✗ Read failed: {e}")
            return None
    
    def read_to_file(self, file_path, address=0x0000, size=65536):
        """Read ECU and save to file"""
        data = self.read_ecu_data(address, size)
        
        if data:
            try:
                with open(file_path, 'wb') as f:
                    f.write(data)
                
                print(f"✓ Saved to: {file_path}")
                print(f"  File size: {len(data)} bytes")
                
                return True
            except Exception as e:
                print(f"✗ Save failed: {e}")
                return False
        
        return False
    
    def _simulate_read(self, address, size):
        """Simulate ECU read (replace with actual FTDI code)"""
        # This is a simulation - replace with actual FTDI read
        import random
        random.seed(address)
        return bytes([random.randint(0, 255) for _ in range(size)])
    
    def _calculate_checksum(self, data):
        """Calculate 16-bit checksum"""
        checksum = 0
        for i in range(0, len(data), 2):
            if i + 1 < len(data):
                word = (data[i] << 8) | data[i + 1]
                checksum = (checksum + word) & 0xFFFF
        return checksum
    
    def get_statistics(self):
        """Get read statistics"""
        return {
            "read_count": self.read_count,
            "last_read": self.last_read["timestamp"] if self.last_read else None,
            "last_size": self.last_read["size"] if self.last_read else 0,
            "last_checksum": self.last_read["checksum"] if self.last_read else 0
        }
