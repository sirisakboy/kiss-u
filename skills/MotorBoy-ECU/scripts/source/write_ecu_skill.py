#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Write ECU Skill
ทักษะการเขียนข้อมูลลง ECU
"""

import os
import time
from datetime import datetime


class WriteECUSkill:
    """Skill: Write data to ECU via FTDI"""
    
    def __init__(self, ftdi_interface=None):
        self.ftdi = ftdi_interface
        self.write_count = 0
        self.last_write = None
    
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
    
    def write_ecu_data(self, data, address=0x0000, verify=True):
        """
        Write data to ECU
        
        Args:
            data: Bytes to write
            address: Start address (default: 0x0000)
            verify: Verify after write (default: True)
        
        Returns:
            bool: True if successful, False if failed
        """
        print(f"✏️ Writing ECU to 0x{address:04X} ({len(data)} bytes)...")
        
        try:
            # Pre-write verification
            if verify:
                print("  Verifying before write...")
            
            # Simulate writing process (replace with actual FTDI write)
            success = self._simulate_write(data, address)
            
            if success:
                # Post-write verification
                if verify:
                    print("  Verifying after write...")
                    verify_success = self._verify_write(data, address)
                    
                    if not verify_success:
                        print("  ⚠️ Verification failed!")
                        return False
                
                self.last_write = {
                    "timestamp": datetime.now().isoformat(),
                    "address": address,
                    "size": len(data),
                    "checksum": self._calculate_checksum(data),
                    "verified": verify
                }
                
                self.write_count += 1
                
                print(f"✓ Write successful: {len(data)} bytes")
                return True
            else:
                print(f"✗ Write failed")
                return False
            
        except Exception as e:
            print(f"✗ Write error: {e}")
            return False
    
    def write_from_file(self, file_path, address=0x0000, verify=True):
        """Write file to ECU"""
        try:
            with open(file_path, 'rb') as f:
                data = f.read()
            
            print(f"📄 Writing from file: {file_path}")
            return self.write_ecu_data(data, address, verify)
            
        except Exception as e:
            print(f"✗ File read error: {e}")
            return False
    
    def _simulate_write(self, data, address):
        """Simulate ECU write (replace with actual FTDI code)"""
        # Simulate write delay
        time.sleep(0.1)
        return True
    
    def _verify_write(self, data, address):
        """Verify written data"""
        # Simulate verification (replace with actual read and compare)
        time.sleep(0.05)
        return True
    
    def _calculate_checksum(self, data):
        """Calculate 16-bit checksum"""
        checksum = 0
        for i in range(0, len(data), 2):
            if i + 1 < len(data):
                word = (data[i] << 8) | data[i + 1]
                checksum = (checksum + word) & 0xFFFF
        return checksum
    
    def get_statistics(self):
        """Get write statistics"""
        return {
            "write_count": self.write_count,
            "last_write": self.last_write["timestamp"] if self.last_write else None,
            "last_size": self.last_write["size"] if self.last_write else 0,
            "last_verified": self.last_write["verified"] if self.last_write else False
        }
