---
name: MotorBoy-Generator
description: MotorBoy mascot image generator V.3 ULTRA — locked-identity prompt system with 2 masters (white-bg studio / RCMB poster), 8 outfits, pose-prop-scene menus, prompt builder tool, and a 7-point Ultrathink quality checklist. Use when asked to create or regenerate a MotorBoy / RCMB mascot image, an ECU REMAP poster or advertisement, or to change outfit (สร้างรูป MotorBoy, เปลี่ยนชุด, โปสเตอร์ RCMB, ภาพโฆษณา ECU REMAP, mascot poster).
metadata:
  version: "3.3.0"
  language: th
  icon: "🖼️"
  tags:
    - mascot
    - image-generation
    - motorboy
    - rcmb
    - poster
    - ecu-remap
    - prompt-builder
  author: MotorBoy_TH
  email: sirisakkhacha@gmail.com
  github: "https://github.com/sirisakboy/sell/tree/main/skills/MotorBoy-Generator/"
  import-mode: read-only
  sync: auto-from-source
---
# MotorBoy Generator — V.3 ULTRA (v3.3.0)
ระบบสร้างรูปมาสคอต MotorBoy แบบล็อกอัตลักษณ์ สกัดจากสเปกแชต "MotorBoy Generator V.3 ULTRA" — ล็อกทั้งหน้า ทั้งแบรนด์ ทั้งตัวหนังสือ สร้างซ้ำกี่รอบหน้าก็ต้องเหมือนเดิม
---
## ⚙️ วิธีทำงาน (3 ขั้น — สูตรนี้ ไม่ใช่แค่ผลลัพธ์)
1. **แปลงคำสั่ง → สูตร:** เรียก `scripts/build_prompt.py` — เมนูทั้งหมดและบล็อกล็อกอยู่ในเครื่องมือ (ไม่ต้องจำ ไม่ต้องก๊อปสูตรเอง)
   ```bash
   python3 scripts/build_prompt.py --list                       # ดูเมนูสด
   python3 scripts/build_prompt.py --order "ชุดไทยโบราณ ท่างัดยาง ถือเหล็กงัดยาง ฉากอู่ซ่อม"
   python3 scripts/build_prompt.py --master 2 --list-defaults    # ค่าเริ่มต้นของ Master 2
   python3 scripts/build_prompt.py --order "..." --checklist     # แนบเช็คลิสต์ไปใน output
   ```
   Exit codes: `0` = สร้างสูตรได้ · `2` = เมนูไม่รู้จัก / ช่องหาย / กำกวม → **หยุด แสดงเมนู อย่าเดา**
2. **ส่ง prompt ไป image generator ที่มีอยู่ในระบบ** — เช่น Pollinations endpoint จาก skill `codex` (`https://gen.pollinations.ai/image/{prompt}`) หรือ generator built-in ที่สนามนั้นมี — ไม่ต้องขอ API ใหม่
3. **เช็คก่อนส่ง:** รัน Ultrathink Checklist (ด้านล่าง) กับรูปที่ออกทุกครั้ง — **ข้อไหนหลุด = สร้างใหม่ทันที** ห้ามส่งงานที่ checklist ไม่ผ่าน

## 🔒 บล็อกล็อกอัตลักษณ์ V.3 (ห้ามแก้ — ทุก Master ทุกชุด)
Use the exact same character, locked identity, do not change his face.
Thai male mascot MotorBoy, age 35-40, short spiky black hair, faded sides, neatly trimmed short beard and mustache, medium tan skin, confident slight smile, thick eyebrows, sharp eyes.
Signature item: Black watch on left wrist - MUST appear in every outfit.
Brand DNA: Black-Red-White color only. Must have "M MotorBoy" or "RCMB MotorBoy" logo at least 1 place.
Photorealistic AI mascot, sharp focus, 8k, ultra detailed.

## 🎛️ ระบบ 2 มาสเตอร์
| Master | ใช้ตอน | บทบาท |
|--------|--------|-------|
| **1 — ตัวพื้นขาว** | สร้างรูปทั่วไป, เปลี่ยนชุดอิสระ | สตูดิโอพื้นขาว / เปลี่ยนฉากได้ — หน้า + หนวด + ผม + นาฬิกาดำ = **ล็อกตาย** |
| **2 — ตัว RCMB Poster** | ทำภาพโฆษณา / ปกเพจ / โปรโมท ECU | ชุดแจ็คเก็ตดำ-แดง **RCMB MotorBoy** อกซ้าย + โลโก้เฟืองประแจที่แขนขวา · ถือแท็บเล็ต **MotorBoy ECU REMAP** + ชูนิ้วโป้ง · ฉากหลังต้องมีป้าย **RCMB AI MASCOT** + ป้าย **MotorBoy ECU REMAP** + รถม่วง-น้ำเงิน |

**กฎเลือกมาสเตอร์:** อยากเปลี่ยนชุด → Master 1 · อยากทำโปสเตอร์ขายของ → Master 2

## 📐 สูตร V.3
```
[บล็อคล็อค V.3] + MASTER: [MASTER] + OUTFIT: [OUTFIT] + POSE: [POSE] + PROP: [PROP] + BACKGROUND: [SCENE] + TEXT OVERLAY: [TEXT]
```
ช่องเปลี่ยนได้ 6 ช่อง: `MASTER` (1|2) · `OUTFIT` · `POSE` · `PROP` · `SCENE` · `TEXT` (ไม่มี = `none`)

## 📚 เมนู ( authoritative = `build_prompt.py --list` )
- **OUTFIT — 8 ชุด:** 1 Racing Team (ชุดหลักพื้นขาว) · 2 RCMB Jacket (ชุดแจ็คเก็ตโปสเตอร์, Master 2) · 3 ช่างซ่อม (ชุดช่างดำ) · 4 ทางการ (โปโลดำออกงาน) · 5 ชุดแข่ง (เรซซิ่งสูทเต็มตัว) · 6 ชุดไทยทำงาน (เสื้อไทยดำ-แดง) · 7 ชุดไทยโบราณ (เสื้อไทยดำลายทอง + โจงกระเบน + สไบแดง) · 8 ชุด Kimono (กิโมโนดำลายคลื่นแดง-ขาว + โอบิแดง)
- **POSE — 6 ท่า:** กอดอก / ชูนิ้วโป้ง / นั่งยองงัดยาง / นั่งคร่อมรถ / ยืนชี้รถ / ถือแท็บเล็ตจูนรถ
- **PROP — 5 อย่าง:** เหล็กงัดยาง / แท็บเล็ต ECU REMAP / ประแจ / หมวกกันน็อค / ยางรถ
- **SCENE — 4 ฉาก:** อู่ซ่อม MotorBoy Racing Team / พื้นขาวสตูดิโอ / หน้าร้านกลางคืน / โปสเตอร์ ECU
- **TEXT:** `none` (ค่าเริ่มต้น) หรือ preset โปสเตอร์ Master 2 = `RCMB AI MASCOT + MotorBoy ECU REMAP + Read/Clear DTC, Remap/Tune ECU, Sensor Setup, Performance + Ride Better Live Smarter`

**กฎเปลี่ยนชุด V.3:** เปลี่ยนชุดได้ แต่ **หน้า + นาฬิกา + สีดำ-แดง-ขาว + โลโก้ 1 จุด** ห้ามหาย

## 🖼️ เรฟอ้างอิง (assets/)
| ไฟล์ | ใช้ตอน |
|------|--------|
| `assets/master1-white-bg.jpg` | Master 1 — เปรียบเทียบหน้า/ชุด/ท่าพื้นขาว |
| `assets/master2-rcmb-poster.png` | Master 2 — เปรียบเทียบองค์ประกอบโปสเตอร์ครบชุด |
| `assets/reference-poses-collage.png` | เมนูท่า/ชุดที่ทดลองแล้วว่าเวิร์ค |

## ✅ Ultrathink Checklist — ก่อนส่งงานต้องเช็คทุกครั้ง
ถ้าข้อไหนหลุด = **สร้างใหม่ทันที**
- [ ] หน้าเหมือน Master ไหม?
- [ ] หนวดเครายังอยู่ไหม?
- [ ] นาฬิกาดำข้อมือซ้ายอยู่ไหม?
- [ ] โลโก้ MotorBoy มีอย่างน้อย 1 จุดไหม?
- [ ] สีหลุดไปสีอื่นไหม? (ต้องดำ-แดง-ขาวเท่านั้น)
- [ ] มือเพี้ยน / นิ้วเกินไหม?
- [ ] ตัวหนังสือสะกดถูกไหม? (RCMB / MotorBoy / ECU REMAP)


### 🧠 โหมด x100 /think + ultrathink — ประมวลผลรอบสุดท้าย
ก่อนส่งงานจริงทุกครั้ง: เปิดโหมดคิดลึกสุดขีด (`/think` + `ultrathink`) แล้ววนตรวจซ้ำได้สูงสุด ×100 รอบ — **หยุดเมื่อสงสัยเป็นศูนย์เท่านั้น**
- ไล่ Ultrathink Checklist ทุกข้อซ้ำ ไม่ใช่ผ่านครั้งเดียวแล้วจบ
- จับข้อผิดพลาดตัวเอง: หน้าเพี้ยน? สีหลุด? ตัวหนังสือผิด? มือเกินนิ้ว? — เทียบกับ master ทุกจุด
- เช็ค prompt / เมนู / เวอร์ชันที่ใช้จริง ตรงกับที่รายงานหรือไม่
- "คร่าวๆ พอ" = ยังไม่ผ่าน — ส่งได้เฉพาะตอนไม่เหลือข้อสงสัย

## ⛔ Negative Prompt (ตายตัว — ใช้ทุกครั้ง)
```
different face, changed face, no beard, clean shaven, long hair, smiling wide, different logo, wrong text, misspelled text, cartoon, anime, blurry, deformed hands, extra fingers, wrong colors
```
---
## 📌 ตัวอย่างสั่งแบบสั้น (สูตรจะแปลงให้เอง)
> ชุดไทยโบราณ ท่างัดยาง ถือเหล็กงัดยาง ฉากอู่ซ่อม

```bash
python3 scripts/build_prompt.py --order "ชุดไทยโบราณ ท่างัดยาง ถือเหล็กงัดยาง ฉากอู่ซ่อม" --checklist
```
→ MASTER = 1 · OUTFIT = 7 · POSE = นั่งยองงัดยาง · PROP = เหล็กงัดยาง · SCENE = อู่ซ่อม MotorBoy Racing Team · TEXT = none
