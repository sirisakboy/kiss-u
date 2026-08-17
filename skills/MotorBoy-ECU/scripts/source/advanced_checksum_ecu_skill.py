#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Advanced Checksum Skill
ทักษะตรวจสอบ Checksum แบบก้าวหน้า (จาก additional-tools)
Integrates: hex_checksum_verifier.py + advanced_ecu_checksum.py
"""

import os
import sys
from datetime import datetime

# Add additional-tools to path
ADDITIONAL_TOOLS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'additional-tools'
)
sys.path.insert(0, ADDITIONAL_TOOLS_PATH)


class AdvancedChecksumECUSkill:
    """Skill: Advanced Checksum Verification (from additional-tools)"""
    
    def __init__(self):
        self.checksum_count = 0
        self.last_checksum = None
        self.tools_loaded = self._load_tools()
    
    def _load_tools(self):
        """Load additional tools"""
        tools = {
            "hex_verifier": False,
            "advanced_checksum": False
        }
        
        try:
            import hex_checksum_verifier
            tools["hex_verifier"] = True
        except Exception as e:
            print(f"⚠️ hex_checksum_verifier not loaded: {e}")
        
        try:
            import advanced_ecu_checksum
            tools["advanced_checksum"] = True
        except Exception as e:
            print(f"⚠️ advanced_ecu_checksum not loaded: {e}")
        
        return tools
    
    def verify_hex_checksum(self, file_path):
        """
        Verify HEX file checksum
        
        Args:
            file_path: Path to HEX file
        
        Returns:
            dict: Verification result
        """
        print(f"🔍 Verifying HEX checksum: {file_path}...")
        
        if not self.tools_loaded["hex_verifier"]:
            print("  ⚠️ HEX verifier not available")
            return {
                "valid": False,
                "error": "HEX verifier tool not loaded"
            }
        
        try:
            from hex_checksum_verifier import HexChecksumVerifier
            
            verifier = HexChecksumVerifier()
            
            # Verify checksum
            result = verifier.verify_file(file_path)
            
            self.last_checksum = {
                "timestamp": datetime.now().isoformat(),
                "type": "HEX",
                "file": file_path,
                "valid": result.get("valid", False),
                "checksum": result.get("checksum", "N/A")
            }
            
            self.checksum_count += 1
            
            print(f"  {'✓' if result.get('valid') else '✗'} Checksum: {result.get('checksum', 'N/A')}")
            
            return result
            
        except Exception as e:
            print(f"  ✗ Verification failed: {e}")
            return {
                "valid": False,
                "error": str(e)
            }
    
    def calculate_advanced_checksum(self, file_path, checksum_type="16bit"):
        """
        Calculate advanced ECU checksum
        
        Args:
            file_path: Path to ECU file
            checksum_type: Type of checksum (16bit, 32bit, CRC8, CRC16, XOR)
        
        Returns:
            dict: Checksum calculation result
        """
        print(f"🔧 Calculating {checksum_type} checksum: {file_path}...")
        
        if not self.tools_loaded["advanced_checksum"]:
            print("  ⚠️ Advanced checksum tool not available")
            return {
                "valid": False,
                "error": "Advanced checksum tool not loaded"
            }
        
        try:
            from advanced_ecu_checksum import ECUChecksumEngine
            
            engine = ECUChecksumEngine()
            
            # Calculate checksum
            result = engine.calculate(file_path, checksum_type)
            
            self.last_checksum = {
                "timestamp": datetime.now().isoformat(),
                "type": checksum_type,
                "file": file_path,
                "valid": result.get("valid", False),
                "checksum": result.get("checksum", "N/A"),
                "calculated": result.get("calculated", "N/A"),
                "stored": result.get("stored", "N/A")
            }
            
            self.checksum_count += 1
            
            print(f"  Calculated: {result.get('calculated', 'N/A')}")
            print(f"  Stored: {result.get('stored', 'N/A')}")
            print(f"  {'✓' if result.get('valid') else '✗'} Match: {result.get('valid', False)}")
            
            return result
            
        except Exception as e:
            print(f"  ✗ Calculation failed: {e}")
            return {
                "valid": False,
                "error": str(e)
            }
    
    def fix_checksum(self, file_path, output_path, checksum_type="16bit"):
        """
        Fix checksum in file
        
        Args:
            file_path: Path to input file
            output_path: Path to output file
            checksum_type: Type of checksum
        
        Returns:
            bool: True if successful
        """
        print(f"🔧 Fixing {checksum_type} checksum...")
        print(f"  Input: {file_path}")
        print(f"  Output: {output_path}")
        
        if not self.tools_loaded["advanced_checksum"]:
            print("  ⚠️ Advanced checksum tool not available")
            return False
        
        try:
            from advanced_ecu_checksum import ECUChecksumEngine
            
            engine = ECUChecksumEngine()
            
            # Fix checksum
            success = engine.fix_checksum(file_path, output_path, checksum_type)
            
            if success:
                print(f"  ✓ Checksum fixed!")
                print(f"  Saved to: {output_path}")
            else:
                print(f"  ✗ Failed to fix checksum")
            
            return success
            
        except Exception as e:
            print(f"  ✗ Fix failed: {e}")
            return False
    
    def batch_verify(self, file_paths):
        """
        Batch verify multiple files
        
        Args:
            file_paths: List of file paths
        
        Returns:
            dict: Batch verification results
        """
        print(f"📋 Batch verifying {len(file_paths)} files...")
        
        results = {
            "total": len(file_paths),
            "valid": 0,
            "invalid": 0,
            "errors": 0,
            "files": []
        }
        
        for file_path in file_paths:
            result = self.verify_hex_checksum(file_path)
            
            file_result = {
                "file": file_path,
                "valid": result.get("valid", False)
            }
            
            if result.get("valid"):
                results["valid"] += 1
            elif result.get("error"):
                results["errors"] += 1
                file_result["error"] = result["error"]
            else:
                results["invalid"] += 1
            
            results["files"].append(file_result)
        
        print(f"\n  Valid: {results['valid']}")
        print(f"  Invalid: {results['invalid']}")
        print(f"  Errors: {results['errors']}")
        
        return results
    
    def get_statistics(self):
        """Get checksum statistics"""
        return {
            "checksum_count": self.checksum_count,
            "last_checksum": self.last_checksum["timestamp"] if self.last_checksum else None,
            "last_type": self.last_checksum["type"] if self.last_checksum else None,
            "tools_loaded": sum(self.tools_loaded.values()),
            "tools_available": len(self.tools_loaded),
            "hex_verifier": self.tools_loaded["hex_verifier"],
            "advanced_checksum": self.tools_loaded["advanced_checksum"]
        }
