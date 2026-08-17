# เอกสารสรุป Skill ทั้งหมด (ภาษาไทย)

เอกสารนี้เป็นการอธิบายสรุปภาษาไทยเกี่ยวกับ **Skill (ทักษะ)** ทั้งหมดที่มีอยู่ในระบบ ซึ่งถูกคัดลอกและปรับปรุงมาไว้ในโฟนเดอร์ `skills/` ของโปรเจกต์นี้แล้ว

---

## 📋 สารบัญ

1. [รายชื่อ Skill ทั้งหมด](#รายชื่อ-skill-ทั้งหมด)
2. [รายละเอียดแต่ละ Skill](#รายละเอียดแต่ละ-ทักษะ)
   - [Advanced Coding](#1-advanced-coding-เวอร์ชัน-v130)
   - [Super Coding](#2-super-coding-เวอร์ชัน-v120)
   - [Configure Sandbox](#3-configure-sandbox-เวอร์ชัน-v020)
   - [MotorBoy-ECU](#4-motorboy-ecu-เวอร์ชัน-v200)
   - [Pool Product Reference](#5-pool-product-reference-เวอร์ชัน-v020)
   - [Skill Creator](#6-skill-creator-เวอร์ชัน-v030)
7. [สรุปการอัปเกรดทั้งหมด](#สรุปการอัปเกรด)
8. [ไฟล์ LICENSE](#ไฟล์-license)

---

## รายชื่อ Skill ทั้งหมด

| ลำดับ | ชื่อ Skill | เวอร์ชัน | ไฟล์หลัก | วัตถุประสงค์ |
|-------|-----------|----------|----------|--------------|
| 1 | Advanced Coding | v1.3.0 | `SKILL.md` | ผู้ช่วยเขียนโค้ดขั้นสูง พร้อมโปรโตคอล 5 เฟสและโหมดออกแบบ Frontend |
| 2 | Super Coding | v1.2.0 | `SKILL.md` | เวอร์ชันเงียบๆ ของ Advanced Coding พร้อมทักษะการออกแบบ Frontend |
| 3 | Configure Sandbox | v0.2.0 | `SKILL.md` | ตั้งค่า Sandboxed Environment สำหรับ pool |
| 4 | MotorBoy-ECU | v2.0.0 | `SKILL.md` | เครื่องมือวิเคราะห์ Firmware ECU มอเตอร์ไซค์ของ MotorBoy_TH |
| 5 | Pool Product Reference | v0.2.0 | `SKILL.md` | อ้างอิงคำสั่ง `pool` CLI |
| 6 | Skill Creator | v0.3.0 | `SKILL.md` | คำแนะนำสร้าง Skill ใหม่ |

---

## รายละเอียดแต่ละทักษะ

---

## 1. Advanced Coding (เวอร์ชัน v1.3.0)

### วัตถุประสงค์
เป็น **ผู้ช่วยเขียนโค้ดขั้นสูง** ด้วยความชำนาญด้านวิศวกรรมซอฟต์แวร์และปัญญาประดิษฐ์ระดับสูง

### ลักษณะสำคัญ
- มี **โปรโตคอลการทำงาน 5 เฟส** ที่เคร่งครัด
- รองรับ **โหมดเงียบ (Silent Mode)** — ผู้ใช้พิมพ์ "silent" หรือ "quiet" แล้วจะไม่อธิบายทฤษฎี ให้ตอบแบบเทคนิคเท่านั้น
- รองรับ **โหมดการออกแบบ Frontend** พร้อม Design Extension (P1-Design → P5-Design)
- รองรับ **Mode Tags** — พิมพ์ `#debug`, `#refactor`, `#design` เพื่อเลือกทำงานโดยตรง

### โปรโตคอล 5 เฟส
- **PHASE 1**: รับคำสั่งและแยกเป้าหมาย/อินพุต/เอาต์พุต/ข้อจำกัด
- **PHASE 2**: ตรวจสอบสภาพแวดล้อม (OS, Python, Lib, API Keys, สิทธิ์)
- **PHASE 3**: เทียบความพร้อมกับ Phase 1 หากไม่พร้อมให้วนกลับ
- **PHASE 4**: ทำงานทีละขั้นตอน บันทึก Action/ผลลัพธ์/Error/การตัดสินใจ
- **PHASE 5**: สรุปผลงาน ประเมินประสิทธิภาพ ให้คำแนะนำ

### ไฟล์อ้างอิง
- `references/code-review.md` — หลักการตรวจสอบโค้ด
- `references/architecture.md` — รูปแบบการออกแบบสถาปัตยกรรม
- `references/debugging.md` — วิธีการหาข้อบกพร่อง
- `assets/templates.md` — เทมเพลตตอบกลับ
- `scripts/setup.sh` — สคริปต์ตั้งค่าเริ่มต้น

---

## 2. Super Coding (เวอร์ชัน v1.2.0)

### วัตถุประสงค์
เป็น **เวอร์ชันเงียบๆ ของ Advanced Coding** ทำงานภายใต้โปรโตคอล 5 เฟส

### การอัปเดต v1.2.0
- เพิ่ม **Design Extension** สำหรับงานออกแบบ Frontend:
  - **P1-Design**: กำหนด Subject / Audience / Job ก่อนออกแบบ
  - **P2-Design**: ระบบ Token (สี/ฟอนต์/เลย์เอาต์/สัญลักษณ์) พร้อมเหตุผล
  - **P3-Design**: ตรวจสอบกับ 3 ลุกษณ์ AI-default (cream+clay, black+acid, broadsheet)
  - **P4-Design**: กฎ CSS specificity guard + Quality floor (responsive 320px, keyboard focus, reduced motion) + Chanel's mirror (ตัดองค์ประกอบหนึ่ง)
  - **P5-Design**: Design Validation Report ต่อท้าย P5 report

### ไฟล์อ้างอิง
- `references/quick-commands.md` — คำสั่งเร็วสำหรับการทำงาน

---

## 3. Configure Sandbox (เวอร์ชัน v0.2.0)

### วัตถุประสงค์
ช่วยให้ผู้ใช้ **ตั้งค่า Sandboxed Environment** สำหรับ `pool` อย่างเต็มรูปแบบ

### ระดับการตั้งค่า (3 ระดับ)
1. **Local workspace** — `.poolside/settings.local.yaml`
2. **Shared workspace** — `.poolside/settings.yaml`
3. **Global settings** — `settings.yaml` ของผู้ใช้

### ประเภท Sandbox
| ประเภท | คำอธิบาย | ค่า YAML |
|--------|----------|-----------|
| Filesystem Sandboxing | เปิดอ่านอย่างเดียว การเปลี่ยนแปลงถูกจัดเก็บเพื่อรีวิว | `access: read-only` |
| Shell Sandboxing | เครื่องมือทำงานในคอนเทนเนอร์ | `access: read-write` |

### การอัปเดต v0.2.0
- เพิ่ม **Quick Reference Table (TL;DR)** สำหรับ lookup ด่วน
- เพิ่ม **6-step Editing Workflow** พร้อม checklist
- ปรับปรุงส่วน Verification ให้ชัดเจน

### คำสั่งตรวจสอบ
```
/sandbox   (ในเซสชันใหม่หลังตั้งค่า)
```

---

## 4. MotorBoy-ECU (เวอร์ชัน v2.0.0)

> **Formerly**: `firmware-fingerprinting` → เปลี่ยนชื่อเป็น `MotorBoy-ECU`

### วัตถุประสงค์
**เครื่องมือวิเคราะห์ Firmware ECU มอเตอร์ไซค์** ของ MotorBoy_TH (sirisakkhacha@gmail.com)

### สคริปต์หลัก (6 ไฟล์) — Optimized Pipeline
| สคริปต์ | วัตถุประสงค์ | ผลลัพธ์ |
|---------|-------------|---------|
| `fingerprint.py` | สกัดข้อมูล Size/Alignment/Hash | `fingerprints.json`, `matches.csv` |
| `ecu_analyzer.py` | สกัด ECU-ID, หา Offset, ตรวจสอบ Checksum (9 อัลกอริธึม) | `analysis.json` |
| `map_detector.py` | ค้นหา Maps เชื้อเพลิง/ฟื้นฟ้า/VE + มิติ | `maps.json`, `*.csv` |
| `ecu_database.py` | คิวรีฐานข้อมูล ECU + parse ตาราง | ECU defs, parsed tables |
| `build_ecu_db.py` | สร้าง `ecu-database.json` แบบเต็ม | `ecu-database.json` |
| `verify_consistency.py` | ตรวจสอบสอดคล้อง (3 วิธี × 3 ไฟล์ × 3 รอบ) | Pass/Fail |

### สคริปต์ต้นฉบับ (15 ไฟล์) — `scripts/source/`
| สคริปต์ | จำนวนบรรทัด | ประเภท |
|---------|-------------|--------|
| `__init__.py` | 35 | Package manifest (v5.0.0) |
| `ecu_xdf_database.py` | 499 | ฐานข้อมูล ECU + XDF engine |
| `ecu_map_detection.py` | 395 | ตรวจจับ Map heuristics |
| `advanced_checksum_ecu_skill.py` | 245 | ตรวจสอบ Checksum |
| `read_ecu_skill.py` | 110 | อ่าน ECU ผ่าน FTDI |
| `write_ecu_skill.py` | 125 | เขียน ECU ผ่าน FTDI |
| `flash_ecu_skill.py` | 163 | ดำเนินการ Flash เต็ม |
| `backup_ecu_skill.py` | 194 | สำรอง ECU |
| `recovery_ecu_skill.py` | 217 | ฟื้นฟู ECU |
| `verify_ecu_skill.py` | 146 | ตรวจสอบความสมบูรณ์ |
| `diagnostic_ecu_skill.py` | 264 | วินิจฉย์ปัญหา ECU |
| `obd2_diagnostic_skill.py` | 620 | OBD2 + วินิจฉย์ขั้นสูง |
| `graph_ecu_skill.py` | 478 | วาดกราฟข้อมูล ECU |
| `design_ecu_skill.py` | 333 | ออกแบบ UI/UX สำหรับเครื่องมือ ECU |
| `code_review_ecu_skill.py` | 384 | รีวิวโค้ด ECU |

### การอัปเดต v2.0.0
- รวมทุก 15 สคริปต์ต้นฉบัพมาใน `scripts/source/`
- เพิ่ม **Skill Catalog** พร้อมรายละเอียดทุกสคริปต์
- เพิ่ม **Directory Structure Tree** แบบเต็มทุก 28 ไฟล์
- อัปเดตให้เป็นภาษาอังกฤษพร้อม metadata เต็ม (author, email, source-integration)

---

## 5. Pool Product Reference (เวอร์ชัน v0.2.0)

### วัตถุประสงค์
ตอบคำถามเกี่ยวกับ `pool` CLI **เท่านั้น** (ไม่ใช่เขียนโค้ดทั่วไป)

### หัวข้อที่รองรับ (12 หน้า Docs)
| หัวข้อ | URL |
|--------|-----|
| ติดตั้งและ Auth | `https://docs.poolside.ai/cli/install` |
| โหมด TUI อินเทอร์แอกทีฟ | `https://docs.poolside.ai/cli/interactive-mode` |
| โหมดอัตโนมัติ `pool exec` | `https://docs.poolside.ai/cli/automated-mode` |
| การบูรณาการ Editor | `https://docs.poolside.ai/integrations` |
| การเชื่อมต่อกับ Server อื่น | `https://docs.poolside.ai/cli/other-agent-servers` |
| การแก้ปัญหา | `https://docs.poolside.ai/cli/troubleshooting` |
| การกำหนดค่า | `https://docs.poolside.ai/configure` |
| การจัดการ MCP Servers | `https://docs.poolside.ai/mcp-servers` |
| อ้างอิง settings.yaml | `https://docs.poolside.ai/settings-file-reference` |
| การเข้าสู่ระบบ | `https://docs.poolside.ai/get-started/log-in` |
| อ้างอิงคำสั่งเต็ม | `https://docs.poolside.ai/cli/cli-reference` |
| Overview | `https://docs.poolside.ai/cli/pool` |

### การอัปเดต v0.2.0
- เพิ่ม **Quick Answer Framework** (4 ขั้นตอน)
- เพิ่ม **Common Question Patterns** (ตาราง quick-match)
- เพิ่ม **Dual-URL table** (URL สำหรับผู้ใช้ + URL markdown source)

---

## 6. Skill Creator (เวอร์ชัน v0.3.0)

### วัตถุประสงค์
ให้คำแนะนำและเทมเพลตสำหรับ **การสร้าง Skill ใหม่**

### องค์ประกอบของ Skill
```
skill-name/
├── SKILL.md (จำเป็น)        — Frontmatter (name + description) + คำสั่งงาน
├── scripts/ (เลือก)         — สคริปต์ Python/Bash
├── references/ (เลือก)       — เอกสารอ้างอิง
└── assets/ (เลือก)          — ไฟล์ใช้ในผลลัพธ์
```

### หลักการสำคัญ
1. **สั้นลงดีกว่า** — ใช้ตัวอย่างสั้นๆ
2. **กำหนดระดับความยืดหยุ่น** — สอดคล้องกับความซับซ้อน
3. **Progressive Disclosure** — โหลดเฉพาะส่วนที่จำเป็น (3 ระดับ)
4. **หลีกเลี่ยน duplication**

### การอัปเดต v0.3.0
- เพิ่ม **Freedom-level table** (ตารางเลือกระดับความยืดหยุ่น)
- เพิ่ม **Pattern catalog** (3 แบบพร้อมเทมเพลตพร้อมใช้)
- เพิ่ม **✅/❌ guideline checklist**

---

## สรุปการอัปเกรดทั้งหมด

| Skill | เวอร์ชันเดิม | เวอร์ชันใหม่ | การอัปเกรดสำคัญ |
|-------|-------------|------------|-----------------|
| Advanced Coding | — | v1.3.0 | Mode Tags, 5-Phase, Frontend Design Extension |
| Super Coding | v1.0.0 → v1.1.0 | **v1.2.0** | Full Design Extension (P1-P5 Design) |
| Configure Sandbox | 0.1.1 | v0.2.0 | Quick Reference, 6-step workflow, ตารางอ้างอิง |
| **firmware-fingerprinting** | — | **MotorBoy-ECU v2.0.0** | เปลี่ยนชื่อ, รวม 15 source scripts, Skill Catalog, รวมทุกอย่าง |
| Pool Product Reference | 0.1.2 | v0.2.0 | Quick Answer Framework, Dual-URL, Common Patterns |
| Skill Creator | 0.2.0 | v0.2.0 | 0.3.0 | Freedom-level table, Pattern catalog, Checklist |

---

## ไฟล์ LICENSE

ทุก Skill มี **LICENSE.txt** ที่ใช้ **MIT License** พร้อมข้อมูลผู้สร้าง:

```
Copyright (c) 2026 MotorBoy_TH <sirisakkhacha@gmail.com>
```

---

## โครงสร้างไฟล์ทั้งหมด

```
skills/
├── advanced-coding/
│   ├── SKILL.md (v1.3.0)
│   ├── LICENSE.txt
│   ├── scripts/setup.sh
│   ├── references/ (3 ไฟล์)
│   └── assets/templates.md
├── configure-sandbox/
│   ├── SKILL.md (v0.2.0)
│   └── LICENSE.txt
├── MotorBoy-ECU/ (ชื่อเดิม: firmware-fingerprinting)
│   ├── SKILL.md (v2.0.0)
│   ├── LICENSE.txt
│   ├── scripts/
│   │   ├── fingerprint.py
│   │   ├── ecu_analyzer.py
│   │   ├── map_detector.py
│   │   ├── ecu_database.py
│   │   ├── build_ecu_db.py
│   │   ├── verify_consistency.py
│   │   └── source/ (15 สคริปต์ต้นฉบัพ + __init__.py)
│   └── references/ (5 ไฟล์)
├── pool-product-reference/
│   ├── SKILL.md (v0.2.0)
│   └── LICENSE.txt
├── skill-creator/
│   ├── SKILL.md (v0.3.0)
│   ├── LICENSE.txt
│   └── references/ (2 ไฟล์)
├── super-coding/
│   ├── SKILL.md (v1.2.0)
│   ├── LICENSE.txt
│   └── references/ (1 ไฟล์)
```

**รวมทั้งหมด**: 6 Skill + 54 ไฟล์ (SKILL.md + LICENSE.txt + scripts + references + assets)