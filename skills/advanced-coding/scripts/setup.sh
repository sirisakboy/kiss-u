#!/bin/bash
# Setup script สำหรับ Poolside Advanced Coding Configuration

echo "🚀 ตั้งค่า Poolside AI สไตล์โมเดลชั้นนำ"
echo "=================================="

# ตรวจสอบว่ามี pool ติดตั้งหรือไม่
if ! command -v pool &> /dev/null; then
    echo "❌ กรุณาติดตั้ง pool CLI ก่อน"
    exit 1
fi

echo "✅ pool CLI พบแล้ว"

# แสดง skills ที่มี
echo ""
echo "📋 Skills ที่พร้อมใช้งาน:"
pool skills list 2>/dev/null || echo "   - advanced-coding (ใหม่)"

# แสดงคำแนะนำ
echo ""
echo "📝 คำแนะนำการใช้งาน:"
echo ""
echo "1. เมื่อใช้งาน ให้ส่ง prompt แบบนี้:"
echo ""
echo "   ฉันต้องการให้คุณทำงานแบบ advanced-coding โดย:"
echo "   - สรุปแนวคิดสั้นๆ ก่อนโค้ด"
echo "   - ระบุ edge cases/security/performance"
echo "   - ให้โค้ดที่ทำงานได้ 100%"
echo "   - อธิบายวิธีใช้งานหลังโค้ด"
echo ""
echo "2. หรือใช้ /plan เพื่อวิเคราะห์ลึกก่อนแก้"
echo ""
echo "3. เพื่อเพิ่ม MCP servers ใช้:"
echo "   pool mcp add filesystem -- npx -y @modelcontextprotocol/server-filesystem"
echo "   pool mcp add fetch -- npx -y @mcp/server-fetch"
echo ""
echo "✨ เรียบร้อย! เริ่มใช้งานด้วยการพิมพ์: pool"
echo "   หรือใช้แบบอัตโนมัติ: POOLSIDE_API_KEY=YOUR_KEY pool exec -p 'Your prompt'"