---
scope: Tích hợp API checklist + Discord webhook — endpoint, mapping, trigger points
when_to_read: Sửa logic API call, mapping folder→module, hoặc format notification
last_verified: 2026-04-22
source_of_truth: maestro_guardian.py (constants và hàm update_checklist_api)
---

# Tích hợp API Checklist

## TL;DR
Mỗi khi guardian detect flow PASS/FAIL, gọi `PATCH` lên dashboard với payload `{platform, checklist:[{module, status}]}`. Folder của flow được map sang module name qua `CHECKLIST_MAPPING`. Token + webhook URL hardcode trong guardian. Có nhiều bug liên quan — xem `05-known-issues.md`.

## Endpoint (invariant)

```
PATCH https://auto-build.abc-elearning.org/api/releases/app/<app_name>/checklist
Authorization: Bearer <token>
Content-Type: application/json
```

Payload:
```json
{
  "platform": "ios" | "android",
  "checklist": [
    { "module": "<module_name>", "status": "pass" | "fail" }
  ]
}
```

## Mappings — source of truth là code

⚠️ Các bảng dưới đây **snapshot từ code tại `last_verified`**. Nếu code khác → code đúng, cập nhật doc.

### `CHECKLIST_MAPPING` (folder → module)

Định nghĩa trong `maestro_guardian.py` (constant `CHECKLIST_MAPPING`):

| Folder | Module | Ghi chú |
|---|---|---|
| Diagnostic | `diagnostic` | |
| Final | `final_test` | |
| Login | `login` | Current: đang bị comment trong `appModul.yaml` → không trigger |
| Audio | `audio` | |
| Custom | `home_custom_test` | |
| Daily | `learning` | 5 folder cùng module này ↓ |
| Practice | `learning` | |
| Study | `learning` | |
| Passing | `learning` | |
| Arena | `learning` | |
| Onboarding | `general_interface` | |
| **Token** | — | **không có trong mapping** → không bao giờ gửi |
| **ClosePopup** | — | sub-flow dùng chung, không cần mapping |

**Invariant**: 5 folder cùng map `learning` → API server phải xử lý merge/last-write-wins. Hành vi server chưa được verify trong code, cần confirm.

### `APP_NAME_MAPPING` (app_id → app_name)

Định nghĩa trong `maestro_guardian.py` (constant `APP_NAME_MAPPING`):

| app_id | app_name | Ghi chú |
|---|---|---|
| com.abc.aws | saa-c03 | |
| com.abc.asvabtest | asvab | |
| com.sima.asvab | asvab | |

**Fallback khi không match**: `app_id.split('.')[-1].replace('test', '')`.
- `com.abc.ccna` → `ccna`
- `com.sima.fsot` → `fsot`
- `com.abc.nclexrntest` → `nclexrn`

⚠️ `update_checklist.py` (utility standalone) **không** đọc `APP_NAME_MAPPING` — chỉ dùng fallback → gọi `com.abc.aws` sẽ gửi sai `app_name = "aws"` thay vì `"saa-c03"`.

## Trigger points (trong `run_maestro()`)

| Khi nào | Detector block | Gọi API | Discord |
|---|---|---|---|
| Flow hoàn thành PASS | `# 3. Kết thúc Flow` | `update_checklist_api(..., "PASS")` | gộp vào tổng kết cuối |
| Line chứa error keyword | `# 2. Phát hiện lỗi Crash` | `update_checklist_api(..., "FAIL")` | chỉ 1 lần đầu + screenshot |
| Process kết thúc | cuối `run_maestro()` | — | 1 message tổng kết PASS/FAIL |

Error keywords hiện tại (gây false-positive — xem `05-known-issues.md`): `"No visible element found"`, `"Could not find"`, `"Assertion failed"`, `"Error:"`.

## Hành vi `update_checklist_api()`

Xem hàm trong `maestro_guardian.py`. Các điểm đáng lưu ý:

1. **Im lặng khi folder không có trong mapping**: `if not module: return` — không log gì. Khi debug bị rối → xem `05-known-issues.md` (Bug silent-skip).
2. **Không retry khi API lỗi**: chỉ `except Exception` và log. Mất cập nhật khi chập mạng.
3. **Chỉ log HTTP status**, không log response body → khó debug server 4xx/5xx.

## Discord Webhook

`WEBHOOK_URL` constant đầu `maestro_guardian.py` (hardcode).

### Format crash message

```
🔴 **APP TEST FAILED**
🆔 `<app_id>`
📱 Device: `<device_id>`
🛑 Lỗi tại flow: `<flow_path>`
📝 Chi tiết:
```<line>```
📝 Logs:
```<5 dòng cuối>```
```
+ screenshot đính kèm (từ `outputs/` hoặc `debug/`, chọn file `.png` mới nhất).

### Format success message

```
🟢 **APP TEST PASSED**
🆔 `<app_id>`
📊 Kết quả:
✅ `<flow>.yaml`: PASS
❌ `<flow>.yaml`: FAILED (Crash)
...
```

### Ràng buộc
- Chỉ gửi **1 crash message đầu tiên** (biến `last_error_notified`) để tránh spam.
- API checklist vẫn gọi trên **mọi** crash detection trigger (không bị giới hạn).
