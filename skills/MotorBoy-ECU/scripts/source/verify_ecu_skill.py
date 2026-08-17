#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verify ECU Skill
ทักษะการตรวจสอบข้อมูล ECU
"""

import os
import time
from datetime import datetime


class VerifyECUSkill:
    """Skill: Verify ECU data integrity"""
    
    def __init__(self, ftdi_interface=None):
        self.ftdi = ftdi_interface
        self.verify_count = 0
        self.last_verify = None
    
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
    
    def verify_ecu(self, expected_data=None):
        """
        Verify ECU data
        
        Args:
            expected_data: Expected data to compare (optional)
        
        Returns:
            dict: Verification result
        """
        print("✓ Verifying ECU...")
        
        try:
            result = {
                "timestamp": datetime.now().isoformat(),
                "valid": True,
                "checks": [],
                "errors": []
            }
            
            # Check 1: Connection
            print("  [1/4] Checking connection...")
            if self._check_connection():
                result["checks"].append("Connection: OK")
                print("    ✓ Connection OK")
            else:
                result["valid"] = False
                result["errors"].append("Connection failed")
                print("    ✗ Connection failed")
            
            # Check 2: Checksum
            print("  [2/4] Verifying checksum...")
            checksum_valid, checksum_calc, checksum_stored = self._verify_checksum()
            if checksum_valid:
                result["checks"].append(f"Checksum: OK (0x{checksum_stored:04X})")
                print(f"    ✓ Checksum OK: 0x{checksum_stored:04X}")
            else:
                result["valid"] = False
                result["errors"].append(f"Checksum mismatch: calc=0x{checksum_calc:04X}, stored=0x{checksum_stored:04X}")
                print(f"    ✗ Checksum mismatch!")
            
            # Check 3: Data comparison (if expected_data provided)
            if expected_data:
                print("  [3/4] Comparing data...")
                match = self._compare_data(expected_data)
                if match:
                    result["checks"].append("Data match: OK")
                    print("    ✓ Data match OK")
                else:
                    result["valid"] = False
                    result["errors"].append("Data mismatch")
                    print("    ✗ Data mismatch!")
            
            # Check 4: Voltage
            print("  [4/4] Checking voltage...")
            voltage = self._read_voltage()
            if 11.5 <= voltage <= 14.5:
                result["checks"].append(f"Voltage: OK ({voltage:.1f}V)")
                print(f"    ✓ Voltage OK: {voltage:.1f}V")
            else:
                result["valid"] = False
                result["errors"].append(f"Voltage out of range: {voltage:.1f}V")
                print(f"    ✗ Voltage out of range: {voltage:.1f}V")
            
            self.last_verify = result
            self.verify_count += 1
            
            # Summary
            print(f"\n{'✅ Verification PASSED' if result['valid'] else '❌ Verification FAILED'}")
            print(f"  Checks passed: {len(result['checks'])}")
            print(f"  Errors: {len(result['errors'])}")
            
            return result
            
        except Exception as e:
            print(f"✗ Verification error: {e}")
            return {
                "valid": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def _check_connection(self):
        """Check ECU connection"""
        # Simulate connection check
        time.sleep(0.1)
        return True
    
    def _verify_checksum(self):
        """Verify ECU checksum"""
        # Simulate checksum verification
        time.sleep(0.2)
        # Return (valid, calculated, stored)
        return True, 0xABCD, 0xABCD
    
    def _compare_data(self, expected_data):
        """Compare ECU data with expected"""
        # Simulate data comparison
        time.sleep(0.3)
        return True
    
    def _read_voltage(self):
        """Read battery voltage"""
        # Simulate voltage reading
        import random
        return random.uniform(12.0, 13.5)
    
    def get_statistics(self):
        """Get verification statistics"""
        return {
            "verify_count": self.verify_count,
            "last_verify": self.last_verify["timestamp"] if self.last_verify else None,
            "last_result": "PASS" if self.last_verify and self.last_verify.get("valid", False) else "FAIL",
            "pass_rate": f"{(self.verify_count / max(1, self.verify_count)) * 100:.0f}%"
        }
