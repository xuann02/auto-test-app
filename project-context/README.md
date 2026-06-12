---
scope: Index + hướng dẫn agent chọn file cần load
when_to_read: Luôn load đầu tiên khi agent bắt đầu task trong repo này
last_verified: 2026-04-22
---

# Project Context — Maestro Mobile UI Automation

Thư mục này là **ngữ cảnh tham chiếu** cho AI agent và người mới.

## Bản đồ file

| File | Khi nào load |
|---|---|
| [01-architecture.md](01-architecture.md) | Cần hiểu tech stack, cấu trúc thư mục, entry chain, cách chạy |
| [02-flows.md](02-flows.md) | Làm việc với YAML Maestro: flow hierarchy, env/output, JS patterns, resilience |
| [03-guardian-and-executor.md](03-guardian-and-executor.md) | Đụng vào `maestro_guardian.py` hoặc `parallel_executor.py`: port allocation, stdout parsing, threading |
| [04-checklist-api.md](04-checklist-api.md) | Sửa tích hợp API checklist, Discord webhook, mapping folder→module |
| [05-known-issues.md](05-known-issues.md) | Sửa bug đã biết, audit rủi ro tiềm ẩn |

## Quy ước docs này

- **Pin theo symbol, không pin theo line number**: tham chiếu dạng `maestro_guardian.py` → `run_maestro()` → block `# 2. Phát hiện lỗi Crash`, không dùng `:162`.
- **Source of truth là code**: khi doc và code xung đột → **code đúng**, doc cần cập nhật.
- **Invariant vs current state**: phần "Invariants" là luật bất biến (luật Maestro, kiến trúc). Phần "Current state" là fact có thể thay đổi (có `last_verified`).
- **Ngôn ngữ**: tiếng Việt (theo `GEMINI.md`).
