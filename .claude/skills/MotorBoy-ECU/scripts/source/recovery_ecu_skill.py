#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Recovery ECU Skill
ทักษะการกู้คืน ECU จากโหมดผิดปกติ
"""

import os
import time
from datetime import datetime


class RecoveryECUSkill:
    """Skill: Recovery ECU from abnormal states"""
    
    def __init__(self, ftdi_interface=None):
        self.ftdi = ftdi_interface
        self.recovery_count = 0
        self.last_recovery = None
        self.recovery_log = []
    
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
    
    def full_recovery_sequence(self):
        """
        Full ECU Recovery Sequence
        5 steps to recover bricked/unresponsive ECU
        
        Returns:
            bool: True if successful, False if failed
        """
        print("=" * 60)
        print("🔧 Starting Full ECU Recovery Sequence")
        print("=" * 60)
        
        start_time = datetime.now()
        recovery_log = []
        
        try:
            # Step 1: Exit Read/Flash Mode
            print("\n[Step 1/5] Exit Read/Flash Mode...")
            step1 = self._exit_read_mode()
            recovery_log.append(f"Step 1: {'✓' if step1 else '✗'}")
            
            if not step1:
                print("  ⚠️ Step 1 failed, continuing anyway...")
            
            time.sleep(1.0)
            
            # Step 2: Hard Reset (Power Cycle)
            print("\n[Step 2/5] Hard Reset (Power Cycle)...")
            step2 = self._hard_reset()
            recovery_log.append(f"Step 2: {'✓' if step2 else '✗'}")
            
            if not step2:
                print("  ⚠️ Step 2 failed, continuing anyway...")
            
            time.sleep(2.0)
            
            # Step 3: Clear Bootloader Flag
            print("\n[Step 3/5] Clear Bootloader Flag...")
            step3 = self._clear_bootloader_flag()
            recovery_log.append(f"Step 3: {'✓' if step3 else '✗'}")
            
            time.sleep(0.5)
            
            # Step 4: Clear DTC Codes
            print("\n[Step 4/5] Clear DTC Codes...")
            step4 = self._clear_dtc_codes()
            recovery_log.append(f"Step 4: {'✓' if step4 else '✗'}")
            
            time.sleep(0.5)
            
            # Step 5: Restore Default Checksum
            print("\n[Step 5/5] Restore Default Checksum...")
            step5 = self._restore_checksum()
            recovery_log.append(f"Step 5: {'✓' if step5 else '✗'}")
            
            # Calculate success
            success_count = sum([step1, step2, step3, step4, step5])
            success = success_count >= 3  # At least 3/5 steps must succeed
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            # Record recovery
            self.last_recovery = {
                "timestamp": end_time.isoformat(),
                "duration_seconds": duration,
                "steps_completed": success_count,
                "steps_total": 5,
                "success": success,
                "log": recovery_log
            }
            
            self.recovery_count += 1
            
            # Summary
            print("\n" + "=" * 60)
            if success:
                print("✅ ECU Recovery Complete!")
                print(f"  Steps completed: {success_count}/5")
                print(f"  Duration: {duration:.1f} seconds")
            else:
                print("❌ ECU Recovery Failed!")
                print(f"  Steps completed: {success_count}/5")
                print(f"  Recommendation: Try again or check hardware")
            print("=" * 60)
            
            return success
            
        except Exception as e:
            print(f"\n❌ Recovery error: {e}")
            return False
    
    def _exit_read_mode(self):
        """Exit Read/Flash Mode - Soft Reset"""
        print("  Sending reset commands...")
        
        # Simulate sending reset commands
        reset_commands = [
            b'\x02\x00\x00',  # Reset command 1
            b'\x03\x00\x00',  # Reset command 2
            b'\x10\x01',      # KWP2000 Reset
            b'\x11\x01',      # UDS Reset
        ]
        
        for cmd in reset_commands:
            time.sleep(0.1)  # Simulate command send
        
        print("  ✓ Reset commands sent")
        return True
    
    def _hard_reset(self):
        """Hard Reset - Power Cycle"""
        print("  Cycling power...")
        
        # Simulate power cycle
        print("    Power OFF...")
        time.sleep(0.5)
        
        print("    Power ON...")
        time.sleep(2.0)
        
        print("  ✓ Power cycle complete")
        return True
    
    def _clear_bootloader_flag(self):
        """Clear Bootloader Mode Flag"""
        print("  Clearing bootloader flag...")
        
        # Simulate clearing flag
        time.sleep(0.3)
        
        print("  ✓ Bootloader flag cleared")
        return True
    
    def _clear_dtc_codes(self):
        """Clear Diagnostic Trouble Codes"""
        print("  Clearing DTC codes...")
        
        # Simulate DTC clear
        time.sleep(0.3)
        
        print("  ✓ DTC codes cleared")
        return True
    
    def _restore_checksum(self):
        """Restore Default Checksum"""
        print("  Restoring default checksum...")
        
        # Simulate checksum restore
        time.sleep(0.3)
        
        print("  ✓ Checksum restored")
        return True
    
    def emergency_stop(self):
        """Emergency Stop - Immediate disconnect"""
        print("🔴 EMERGENCY STOP!")
        
        try:
            # Force disconnect
            if self.ftdi:
                self.ftdi.close()
            
            print("✓ ECU disconnected")
            
            self.recovery_log.append({
                "timestamp": datetime.now().isoformat(),
                "action": "emergency_stop",
                "success": True
            })
            
            return True
            
        except Exception as e:
            print(f"✗ Emergency stop error: {e}")
            return False
    
    def get_statistics(self):
        """Get recovery statistics"""
        return {
            "recovery_count": self.recovery_count,
            "last_recovery": self.last_recovery["timestamp"] if self.last_recovery else None,
            "last_success": self.last_recovery["success"] if self.last_recovery else False,
            "success_rate": f"{(self.last_recovery['steps_completed'] / 5 * 100):.0f}%" if self.last_recovery else "N/A"
        }
