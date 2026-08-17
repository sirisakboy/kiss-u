# แนวทาง Code Review

เมื่อทำการตรวจสอบโค้ด ให้ใช้เกณฑ์เหล่านี้:

## เกณฑ์การตรวจสอบ

### 1. ความถูกต้อง (Correctness)
- โค้ดทำงานตาม requirements หรือไม่
- มีการจัดการข้อผิดพลาดที่ครอบคลุมหรือไม่
- มีการทดสอบ edge cases หรือไม่

### 2. ความปลอดภัย (Security)
- SQL Injection, XSS, Command Injection
- การตรวจสอบอินพุต (Input Validation)
- การเข้ารหัสข้อมูลสำคัญ

### 3. ประสิทธิภาพ (Performance)
- Time Complexity: O(n), O(n log n), O(1) ฯลฯ
- Space Complexity: การใช้หน่วยความจำ
- การเชื่อมต่อฐานข้อมูล (N+1 query problem)

### 4. ความอ่านได้ (Readability)
- ชื่อตัวแปรและฟังก์ชันเข้าใจง่าย
- โครงสร้างโค้ดชัดเจน
- คอมเมนต์ที่จำเป็น