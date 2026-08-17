# Architecture Patterns

Patterns การออกแบบระบบที่ใช้บ่อย:

## ระบบหลังบ้าน (Backend Patterns)

### 1. Repository Pattern
แยกการเข้าถึงข้อมูล (Data Access) ออกจากธุรกิจ (Business Logic)

### 2. Service Layer Pattern
จัดการตรรกะธุรกิจในเลเยอร์แยก

### 3. Dependency Injection
ลดการพึ่งพา (coupling) และเพิ่มการทดสอบได้

## ระบบขนาดใหญ่ (Scalable Patterns)

### 1. CQRS (Command Query Responsibility Segregation)
แยกการอ่านและเขียนข้อมูล

### 2. Event Sourcing
เก็บข้อมูลเป็น event stream

### 3. Circuit Breaker
ป้องกันระบบล่มต่อเนื่อง

## Microservices Patterns

- API Gateway
- Service Discovery
- Load Balancing
- Distributed Tracing