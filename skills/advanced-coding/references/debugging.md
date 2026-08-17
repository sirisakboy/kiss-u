# Debugging Guide

## ขั้นตอนการหาข้อบกพร่อง

### 1. การทำความเข้าใจปัญหา
- รับรู้อาการผิดพลาด (Error Message)
- หาขั้นตอนที่ทำให้เกิดขึ้น
- ทำซ้ำขั้นตอน (Reproduce)

### 2. การบันทึกข้อมูล (Logging)
เพิ่ม logging เพื่อดูการไหลของข้อมูล:
- Entry/Exit points
- Variable values ที่สำคัญ
- Error handling paths

### 3. เครื่องมือ Debug
- **Python**: pdb, print debugging
- **JavaScript/TypeScript**: debugger, console.log
- **SQL**: EXPLAIN, query execution plan
- **System**: strace, lsof, ps

### 4. Binary Search Debugging
แบ่งโค้ดออกเป็นส่วนๆ เพื่อหาจุดที่ผิดพลาด

## เทคนิคพิเศษ

### Rubber Duck Debugging
อธิบายโค้ดให้กับ "เ duck ยาบ" เพื่อให้ความคิดชัดเจน

### 5 Whys Technique
ถาม "ทำไม" อย่างน้อย 5 ครั้งเพื่อหาสาเหตุรากธรรมชาติ