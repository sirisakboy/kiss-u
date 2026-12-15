# 🔧 Claude Code CyberSecurity Skills — วิธีเรียกใช้

## Reconnaissance & OSINT Automation (v3.1.0)

📁 `01-recon-osint/` | เรียกใช้เมื่อ: Subdomain enumeration or discovery
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Subdomain enumeration or discovery
- DNS reconnaissance, zone transfers, or DNS record analysis
- OSINT gathering on a domain, organization, or person
- Technology fingerprinting or stack identification

## Vulnerability Scanning & Assessment (v3.1.0)

📁 `02-vulnerability-scanner/` | เรียกใช้เมื่อ: Scanning dependencies for known CVEs
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Scanning dependencies for known CVEs
- Auditing `requirements.txt`, `package.json`, `go.mod`, `pom.xml`, `Cargo.toml`
- Reviewing server configurations for security issues
- CVSS scoring or severity calculation

## Exploit Development & Payload Engineering (v3.1.0)

📁 `03-exploit-development/` | เรียกใช้เมื่อ: Developing a PoC (proof-of-concept) for a vulnerability
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Developing a PoC (proof-of-concept) for a vulnerability
- Creating reverse shells, bind shells, or payload generators
- Buffer overflow exploitation or ROP chain construction
- SQL injection, XSS, SSRF, or command injection payloads

## Reverse Engineering & Binary Analysis (v3.1.0)

📁 `04-reverse-engineering/` | เรียกใช้เมื่อ: Analyzing an ELF, PE (exe/dll), Mach-O, or raw binary
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Analyzing an ELF, PE (exe/dll), Mach-O, or raw binary
- Interpreting x86, x64, ARM, MIPS, or RISC-V assembly code
- Reverse engineering firmware from embedded/IoT devices
- Reverse engineering a network protocol

## Malware Analysis & Sandboxing (v3.1.0)

📁 `05-malware-analysis/` | เรียกใช้เมื่อ: Analyzing a suspicious file, binary, or script
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Analyzing a suspicious file, binary, or script
- Generating YARA rules for malware detection
- Setting up a malware analysis sandbox
- Interpreting Cuckoo/CAPE/AnyRun sandbox reports

## Threat Hunting & IOC Analysis (v3.1.0)

📁 `06-threat-hunting/` | เรียกใช้เมื่อ: Extracting IOCs from threat reports, emails, or security advisories
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Extracting IOCs from threat reports, emails, or security advisories
- Mapping behaviors or TTPs to MITRE ATT&CK framework
- Generating hunt hypotheses for a specific threat actor or technique
- Creating Sigma rules, Splunk SPL queries, KQL, or EQL

## Incident Response & Digital Forensics (v3.1.0)

📁 `07-incident-response/` | เรียกใช้เมื่อ: Creating an incident response playbook (ransomware, phishing, breach, etc.)
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Creating an incident response playbook (ransomware, phishing, breach, etc.)
- Evidence collection and chain of custody procedures
- Forensic timeline construction from logs or artifacts
- Memory forensics using Volatility

## Network Security & Traffic Analysis (v3.1.0)

📁 `08-network-security/` | เรียกใช้เมื่อ: Analyzing PCAP or PCAPNG files for suspicious activity
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Analyzing PCAP or PCAPNG files for suspicious activity
- Creating Snort or Suricata detection rules
- Writing Zeek (Bro) scripts for network analysis
- Reviewing firewall rules (iptables, nftables, pf, cloud security groups)

## Web Application Security Testing (v3.1.0)

📁 `09-web-security/` | เรียกใช้เมื่อ: OWASP Top 10 testing or assessment methodology
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- OWASP Top 10 testing or assessment methodology
- SQL injection, XSS, SSRF, SSTI, command injection testing
- API security testing (REST, GraphQL, SOAP)
- Authentication bypass, session management flaws

## Cloud Security & Container Hardening (v3.1.0)

📁 `10-cloud-security/` | เรียกใช้เมื่อ: Auditing AWS IAM, S3, security groups, or cloud services
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Auditing AWS IAM, S3, security groups, or cloud services
- Reviewing Azure RBAC, storage, NSGs, or Key Vault configuration
- Assessing GCP IAM, Cloud Storage, or GKE security
- Scanning Terraform files, CloudFormation templates, or Kubernetes manifests

## CSOC Operations & Playbook Automation (v3.1.0)

📁 `11-csoc-automation/` | เรียกใช้เมื่อ: Triaging SIEM alerts or security events
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Triaging SIEM alerts or security events
- Creating incident response playbooks for SOC analysts
- Designing escalation workflows and notification chains
- Generating SOC shift handover reports

## Log Analysis & SIEM Integration (v3.1.0)

📁 `12-log-analysis/` | เรียกใช้เมื่อ: Parsing Windows Event Logs, Linux syslog, or application logs
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Parsing Windows Event Logs, Linux syslog, or application logs
- Building Splunk SPL, Elastic KQL/EQL, QRadar AQL, or Sentinel KQL queries
- Creating Sigma rules for platform-agnostic detection
- Detecting anomalies or attack patterns in log data

## Cryptographic Analysis & Assessment (v3.1.0)

📁 `13-crypto-analysis/` | เรียกใช้เมื่อ: Auditing SSL/TLS configuration of a server or service
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Auditing SSL/TLS configuration of a server or service
- Evaluating cipher suites for security strength
- Identifying hash algorithms from hash values or code
- Reviewing code for cryptographic implementation flaws

## Red Team Operations & Engagement Planning (v3.1.0)

📁 `14-red-team-ops/` | เรียกใช้เมื่อ: Planning a red team engagement or adversary simulation
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Planning a red team engagement or adversary simulation
- Designing C2 infrastructure (redirectors, team servers, C2 profiles)
- Active Directory attack paths (BloodHound, Kerberoasting, DCSync)
- Lateral movement techniques for authorized engagements

## Blue Team Defense & Hardening (v3.1.0)

📁 `15-blue-team-defense/` | เรียกใช้เมื่อ: Hardening Linux (Ubuntu, RHEL, CentOS, Debian) servers
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Hardening Linux (Ubuntu, RHEL, CentOS, Debian) servers
- Hardening Windows Server or Windows workstations (CIS Benchmarks)
- Creating detection rules (Sigma, Splunk, KQL, YARA, Snort/Suricata)
- Security baseline definition and monitoring

## AI & LLM Security (v3.1.0)

📁 `16-ai-llm-security/` | เรียกใช้เมื่อ: Prompt injection (direct or indirect), jailbreaks, or system-prompt extraction
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Prompt injection (direct or indirect), jailbreaks, or system-prompt extraction
- OWASP LLM Top 10, MITRE ATLAS, or AI/ML threat modeling
- Securing a RAG pipeline, vector database, or retrieval layer
- LLM agent / tool-use / function-calling security and confused-deputy risks

## Mobile Application Security (v3.1.0)

📁 `17-mobile-security/` | เรียกใช้เมื่อ: Android (APK/AAB) or iOS (IPA) application security testing
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Android (APK/AAB) or iOS (IPA) application security testing
- OWASP MASVS / MASTG verification or a mobile pentest checklist
- Decompiling, reversing, or static analysis of a mobile app
- Insecure data storage, hardcoded secrets, or keystore/keychain review

## OT / ICS / SCADA Security (v3.1.0)

📁 `18-ot-ics-security/` | เรียกใช้เมื่อ: ICS / SCADA / OT / DCS security or industrial network assessment
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- ICS / SCADA / OT / DCS security or industrial network assessment
- Modbus, DNP3, S7comm, EtherNet/IP, BACnet, OPC-UA, IEC 61850/104 protocols
- PLC, RTU, HMI, historian, or engineering-workstation security
- Purdue model / ISA-95 segmentation and IT/OT boundary review

## GRC & Compliance (v3.1.0)

📁 `19-grc-compliance/` | เรียกใช้เมื่อ: Risk assessment, risk register, risk scoring, or treatment plans
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Risk assessment, risk register, risk scoring, or treatment plans
- NIST CSF 2.0, NIST SP 800-53, ISO/IEC 27001:2022, SOC 2, PCI DSS 4.0, HIPAA, GDPR, CIS Controls v8
- Control mapping or crosswalk between frameworks
- Gap analysis against a standard or readiness for an audit/certification

## Supply Chain Security (v3.1.0)

📁 `20-supply-chain-security/` | เรียกใช้เมื่อ: SBOM (Software Bill of Materials) generation, validation, or analysis (CycloneDX, SPDX)
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- SBOM (Software Bill of Materials) generation, validation, or analysis (CycloneDX, SPDX)
- Dependency confusion, typosquatting, or malicious/compromised packages (npm, PyPI, RubyGems, crates.io, Maven, Go modules)
- Suspicious `postinstall`/`preinstall` scripts or other package lifecycle hooks
- CI/CD pipeline security — GitHub Actions, GitLab CI, Jenkins hardening

## Threat Intelligence & CTI (v3.1.0)

📁 `21-threat-intelligence/` | เรียกใช้เมื่อ: Extracting, defanging/refanging, normalizing, or deduplicating IOCs from reports, emails, or feeds
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Extracting, defanging/refanging, normalizing, or deduplicating IOCs from reports, emails, or feeds
- Producing a STIX 2.1 bundle, a MISP event, or a TAXII-servable indicator set
- Scoring the reliability of a source or the confidence of an assessment (Admiralty/NATO code, words of estimative probability)
- Applying the Diamond Model, Cyber Kill Chain, or MITRE ATT&CK to structure an intrusion

## Purple Team & Adversary Emulation (v3.1.0)

📁 `22-purple-team/` | เรียกใช้เมื่อ: Planning a purple team engagement, adversary emulation plan, or breach-and-attack-simulation exercise
📄 `scripts/` มีสคริปต์อย่างเป็นระบบ | 📁 `examples/` มีตัวอย่างการใช้
**เรียกใช้เมื่อผู้ใช้ต้องการ:**
- Planning a purple team engagement, adversary emulation plan, or breach-and-attack-simulation exercise
- Choosing and emulating a specific threat actor's TTPs (from CTI / ATT&CK groups)
- Atomic Red Team, MITRE CALDERA, CTID Adversary Emulation Library, or MITRE Engenuity ATT&CK Evaluations
- The detect → tune → re-test validation loop for a technique


# 📦 Poolside Sell Skills — วิธีเรียกใช้ (สกิลที่โหลดแล้ว)

## configure-sandbox
📦 สถานะ: **โหลดแล้ว** ✅
📝 Guide users through configuring local sandboxing in workspace and/or global settings YAML. Use when users ask to enable sandboxing, configure sandboxi
🛠️ เรียกใช้: ให้ผู้ใช้ถามเกี่ยวกับ Guide users through configuring local sandboxing in workspace and/or global sett

## pool-product-reference
📦 สถานะ: **โหลดแล้ว** ✅
📝 Answer questions about the Poolside `pool` CLI itself — installation, interactive (TUI) mode, automated (`pool exec`) mode, editor integration (`pool 
🛠️ เรียกใช้: ให้ผู้ใช้ถามเกี่ยวกับ Answer questions about the Poolside `pool` CLI itself — installation, interactiv

## skill-creator
📦 สถานะ: **โหลดแล้ว** ✅
📝 Guide for creating skills. Use when the user wants to create (or update) a skill to extend the agent's capabilities with specialized knowledge, workfl
🛠️ เรียกใช้: ให้ผู้ใช้ถามเกี่ยวกับ Guide for creating skills. Use when the user wants to create (or update) a skill


## MotorBoy-ECU
📦 สถานะ: **โหลดแล้ว** ✅
📝 Complete Honda motorcycle ECU reverse-engineering toolkit — fingerprint/ECU-ID/checksum/XDF map tools + 10 offline file-work sub-skills (non-destructive, MIT-licensed)
🛠️ เรียกใช้: งานวิเคราะห์/ย้อนกลับ ECU ฮอนด้าแบบออฟไลน์, อ่าน XDF/BIN/log, สร้าง profile ก่อนแฟช

## MotorBoy-Generator
📦 สถานะ: **โหลดแล้ว** ✅
📝 MotorBoy mascot image generator V.3 ULTRA — locked-identity prompt system: 2 masters, 8 outfits, prompt builder + Ultrathink checklist
🛠️ เรียกใช้: สร้าง/เปลี่ยนชุดรูปมาสคอต MotorBoy, ทำโปสเตอร์ RCMB ECU REMAP (สูตรล็อกหน้า + negative prompt)

## advanced-coding
📦 สถานะ: **โหลดแล้ว** ✅
📝 Advanced coding assistant with software architecture expertise — clean code generation, multi-mode operation (completion, refactoring, debugging, architecture), 5-phase protocol
🛠️ เรียกใช้: งานเขียน/รีแฟกเตอร์/ดีบักโค้ดและออกแบบสถาปัตยกรรมขั้นสูง

## codex
📦 สถานะ: **โหลดแล้ว** ✅
📝 Codex skill for ECU XDF map parsing and merging — TunerPro XDF parsing, BIN map extraction, Excel/JSON export, missing-map detection; plus Pollinations AI API (text/image/audio/video/3D)
🛠️ เรียกใช้: แยกตารางจาก XDF/BIN แบบ codex workflow, เรียก Pollinations สร้างภาพ/เสียง

## design-critique
📦 สถานะ: **โหลดแล้ว** ✅
📝 Get structured design feedback on usability, hierarchy, and consistency — trigger with "review this design", a Figma link, or a screenshot
🛠️ เรียกใช้: ขอคำวิจารณ์ดีไซน์/UX อย่างเป็นโครงสร้าง (usability, hierarchy, consistency)

## super-coding
📦 สถานะ: **โหลดแล้ว** ✅
📝 Silent-mode coding assistant — executes tasks directly under a strict 5-phase protocol with zero theory explanation, frontend design-token planning and quality-floor checks
🛠️ เรียกใช้: ให้โค้ดทำงานเงียบๆ ตามโปรโตคอล 5 เฟส ไม่มีทฤษฎีมาคั่น (งาน frontend ด้วย)

## system-edition
📦 สถานะ: **โหลดแล้ว** ✅
📝 Optimize a Linux workstation/server for minimal CPU, RAM and storage usage, stability, and memory/swap efficiency (optimize_system.sh, --dry-run preview)
🛠️ เรียกใช้: ปรับระบบ Linux ให้เบา/นิ่ง — CPU governor, swappiness, zRAM, TCP buffers (ดู --dry-run ก่อนเสมอ)

# 🛡️ Anthropic Cybersecurity Skills — สรุป (818 สกิล)

ทุกสกิลมี `description` ที่ระบุว่าใช้เมื่อใด | มีสคริปต์, references และ assets พร้อมใช้

| ประเภท | จำนวน |
|--------|------|
| 🔍 Vulnerability Scanning | 241 |
| 🛡️ Defense/Detection | 130 |
| 🕵️ Recon/OSINT | 105 |
| ⚔️ Exploitation | 88 |
| ☁️ Cloud Security | 70 |
| 🔐 Cryptography | 37 |
| 🏭 OT/ICS Security | 29 |
| 🔧 Other | 28 |
| 🔄 Reverse Engineering | 18 |
| 🕸️ Web Security | 17 |
| 📱 Mobile Security | 15 |
| 📊 Threat Intelligence | 14 |
| 📜 Forensics | 8 |
| 🔒 Identity & Access | 7 |
| 💻 Malware Analysis | 6 |
| 🌐 Network Security | 5 |

**ทั้งหมดใช้วิธีการ**: อ้างอิง `description` ใน frontmatter มี 'Use when...' อยู่แล้ว
สคริปต์อยู่ใน `scripts/` และเอกสารอ้างอิงอยู่ใน `references/`
