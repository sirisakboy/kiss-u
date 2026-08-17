#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Backup ECU Skill
ทักษะการสำรองข้อมูล ECU
"""

import os
import time
from datetime import datetime


class BackupECUSkill:
    """Skill: Backup ECU data"""
    
    def __init__(self, ftdi_interface=None, backup_dir=None):
        self.ftdi = ftdi_interface
        self.backup_dir = backup_dir or os.path.expanduser("~/Backups")
        self.backup_count = 0
        self.last_backup = None
        
        # Ensure backup directory exists
        os.makedirs(self.backup_dir, exist_ok=True)
    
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
    
    def create_backup(self, ecu_type="ECU", auto_timestamp=True):
        """
        Create backup of ECU data
        
        Args:
            ecu_type: ECU type identifier
            auto_timestamp: Add timestamp to filename (default: True)
        
        Returns:
            str: Backup file path if successful, None if failed
        """
        print(f"💾 Creating ECU backup...")
        print(f"  Type: {ecu_type}")
        
        try:
            # Generate filename
            if auto_timestamp:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"{ecu_type}_Backup_{timestamp}.bin"
            else:
                filename = f"{ecu_type}_Backup.bin"
            
            file_path = os.path.join(self.backup_dir, filename)
            
            # Read ECU data
            print("  Reading ECU data...")
            ecu_data = self._read_ecu_data()
            
            if not ecu_data:
                print("  ✗ Failed to read ECU!")
                return None
            
            # Save to file
            print(f"  Saving to: {file_path}")
            with open(file_path, 'wb') as f:
                f.write(ecu_data)
            
            # Calculate checksum
            checksum = self._calculate_checksum(ecu_data)
            
            # Save checksum file
            checksum_path = file_path + ".sha256"
            with open(checksum_path, 'w') as f:
                f.write(f"{checksum:016X}")
            
            # Record backup
            self.last_backup = {
                "timestamp": datetime.now().isoformat(),
                "file": file_path,
                "size": len(ecu_data),
                "checksum": checksum,
                "ecu_type": ecu_type
            }
            
            self.backup_count += 1
            
            print(f"✓ Backup created successfully!")
            print(f"  File: {filename}")
            print(f"  Size: {len(ecu_data)} bytes ({len(ecu_data)/1024:.1f} KB)")
            print(f"  Checksum: 0x{checksum:016X}")
            
            return file_path
            
        except Exception as e:
            print(f"✗ Backup failed: {e}")
            return None
    
    def list_backups(self, ecu_type=None):
        """List available backups"""
        try:
            backups = []
            
            for filename in os.listdir(self.backup_dir):
                if filename.endswith('.bin'):
                    if ecu_type is None or ecu_type in filename:
                        file_path = os.path.join(self.backup_dir, filename)
                        file_size = os.path.getsize(file_path)
                        file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                        
                        backups.append({
                            "filename": filename,
                            "path": file_path,
                            "size": file_size,
                            "date": file_time
                        })
            
            # Sort by date (newest first)
            backups.sort(key=lambda x: x["date"], reverse=True)
            
            return backups
            
        except Exception as e:
            print(f"Error listing backups: {e}")
            return []
    
    def restore_backup(self, backup_path):
        """Restore ECU from backup"""
        print(f"🔄 Restoring from backup...")
        print(f"  File: {backup_path}")
        
        if not os.path.exists(backup_path):
            print(f"  ✗ Backup file not found!")
            return False
        
        try:
            # Read backup file
            with open(backup_path, 'rb') as f:
                data = f.read()
            
            # Write to ECU
            print("  Writing to ECU...")
            success = self._write_to_ecu(data)
            
            if success:
                print(f"✓ Restore complete!")
                return True
            else:
                print(f"✗ Restore failed!")
                return False
                
        except Exception as e:
            print(f"✗ Restore error: {e}")
            return False
    
    def _read_ecu_data(self):
        """Read data from ECU"""
        # Simulate read (replace with actual FTDI read)
        time.sleep(0.3)
        import random
        return bytes([random.randint(0, 255) for _ in range(65536)])
    
    def _write_to_ecu(self, data):
        """Write data to ECU"""
        # Simulate write (replace with actual FTDI write)
        time.sleep(0.3)
        return True
    
    def _calculate_checksum(self, data):
        """Calculate 64-bit checksum"""
        checksum = 0
        for i in range(0, len(data), 8):
            chunk = data[i:i+8]
            for j, byte in enumerate(chunk):
                checksum = (checksum + (byte << (j * 8))) & 0xFFFFFFFFFFFFFFFF
        return checksum
    
    def get_statistics(self):
        """Get backup statistics"""
        backups = self.list_backups()
        total_size = sum(b["size"] for b in backups)
        
        return {
            "backup_count": self.backup_count,
            "total_backups": len(backups),
            "total_size_bytes": total_size,
            "total_size_mb": total_size / (1024 * 1024),
            "last_backup": self.last_backup["timestamp"] if self.last_backup else None,
            "backup_location": self.backup_dir
        }
