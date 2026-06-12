---
scope: Bug và rủi ro đã phát hiện, chưa sửa
when_to_read: Trước khi modify `maestro_guardian.py` hoặc sửa lỗi API checklist không update
last_verified: 2026-04-22
---

# Bug & rủi ro đã phát hiện

## TL;DR

| ID | Mức độ | Tên ngắn | Vị trí (symbol) |
|---|---|---|---|
| [crash-too-broad](#bug-crash-too-broad) | Cao | Crash detection pop stack quá dễ | `run_maestro` → block `# 2. Phát hiện lỗi Crash` |
| [relative-path](#bug-relative-path) | Cao | Folder resolve `"."` cho relative path | `run_maestro` → block bóc folder (có ở cả detector 2 và 3) |
| [silent-skip](#bug-silent-skip) | Thấp | `update_checklist_api` im lặng khi folder không map | `update_checklist_api()` dòng `if not module: return` |
| [cascade-wrong-level](#bug-cascade-wrong-level) | Trung | Crash cascade không đúng mức flow | detector 2 + 3 |
| [pass-pop-mismatch](#bug-pass-pop-mismatch) | Trung | PASS pop nhầm khi tên TC trùng | detector 3 — `if target in line` |

**Thứ tự sửa đề xuất**: `relative-path` → `silent-skip` → `crash-too-broad` → `cascade-wrong-level` + `pass-pop-mismatch`.

---

## Bug: crash-too-broad

**Vị trí**: `maestro_guardian.py` → hàm `run_maestro()` → block `# 2. Phát hiện lỗi Crash`.

Code hiện tại match 4 chuỗi:
```python
["No visible element found", "Could not find", "Assertion failed", "Error:"]
```

**Vấn đề**: `"Error:"` và `"Could not find"` xuất hiện trong output Maestro ở nhiều tình huống **bình thường**:
- `optional: true` trên action khi element không tồn tại.
- `when: { visible: X }` khi X không hiện.
- JS log qua `console.error`.
- Maestro retry logic nội bộ.

**Hậu quả**: mỗi dòng dạng này chạy `active_flows.pop()`. Sau vài false-positive, stack rỗng → các dòng `COMPLETED` sau không tìm thấy target → không gọi API, không log.

**Triệu chứng quan sát được**: chỉ checklist **đầu tiên** (Onboarding) được update; các checklist sau không log, API không gửi.

**Hướng sửa** (cần xác minh bằng log thực trước khi chốt):
- Siết từ khóa: bỏ `"Error:"`, chỉ giữ chuỗi Maestro xuất khi thật sự fail cấp flow (vd `"Flow ABORTED"`, `"FAILED"`).
- Hoặc: chỉ coi là crash khi Maestro đánh dấu kết thúc flow với `FAILED` / `❌`, không dựa vào log lỗi trong thân flow.

---

## Bug: relative-path

**Vị trí**: `maestro_guardian.py` → hàm `run_maestro()` → block bóc folder (lặp lại ở cả detector 2 và 3).

Code hiện tại:
```python
parts = target.split("/")
folder = parts[-2] if len(parts) >= 2 else None
if folder == "app" and len(parts) >= 3: folder = parts[-3]
```

**Vấn đề**: dispatcher gọi TC bằng đường dẫn tương đối (`app/Daily/dailyChallenge.yaml`):
```yaml
- runFlow: { file: ./TC01.yaml, optional: true }
```

Maestro log `Run ./TC01.yaml...`. Parser bóc: `parts = ['.', 'TC01.yaml']` → `folder = '.'` → `CHECKLIST_MAPPING.get('.')` → `None` → `update_checklist_api` return ngay, không log, không call.

**Hướng sửa**:
- Khi push vào `active_flows`, resolve relative path dựa vào flow cha: `./TC01.yaml` + cha `app/Daily/dailyChallenge.yaml` → lưu `app/Daily/TC01.yaml`.
- Hoặc fallback đơn giản: khi folder resolve ra `.`, dùng folder của flow cha còn lại trong `active_flows`.

---

## Bug: silent-skip

**Vị trí**: `maestro_guardian.py` → hàm `update_checklist_api()` → 2 dòng đầu:
```python
module = CHECKLIST_MAPPING.get(folder)
if not module: return
```

**Vấn đề**: return mà không log → khi debug bị `relative-path`, không có dấu vết nào cho thấy hàm đã được gọi nhưng skip.

**Hướng sửa**: thêm log warning trước `return`:
```python
if not module:
    print(f"⚠️ [API] folder '{folder}' không có trong CHECKLIST_MAPPING, skip", flush=True)
    return
```

---

## Bug: cascade-wrong-level

**Vị trí**: `maestro_guardian.py` → hàm `run_maestro()` → detector 2 + 3.

**Vấn đề 1**: khi crash detect, chỉ `active_flows[-1]` bị đánh FAIL. Nếu crash thực sự do flow cha (dispatcher), stack có nhiều entry — chỉ flow trên cùng bị đánh dấu.

**Vấn đề 2 (ngược lại — PASS giả)**: nếu crash trong TC con nhưng dispatcher dùng `optional: true`, Maestro vẫn COMPLETED module → khi `dailyChallenge.yaml... COMPLETED` xuất hiện, detector 3 gửi PASS cho `Daily/learning`. Trong khi thực tế TC01 đã FAIL.

**Hướng sửa**: cần chiến lược rõ ràng, chọn 1:
- Flag `module_failed[folder] = True` khi có TC fail; lúc dispatcher COMPLETED, gửi FAIL thay vì PASS.
- Hoặc bỏ `optional: true` ở dispatcher để crash TC lan ra — thay đổi hành vi test.

---

## Bug: pass-pop-mismatch

**Vị trí**: `maestro_guardian.py` → hàm `run_maestro()` → detector 3 → dòng `if target in line`.

**Vấn đề**: so sánh substring. Nếu stack chứa 2 `./TC01.yaml` (đến từ folder khác nhau), line `Run ./TC01.yaml... COMPLETED` sẽ match top stack — có thể không phải đúng TC vừa hoàn thành.

Hiện tại do `appModul.yaml` gọi các module **tuần tự** nên stack ít khi có 2 TC cùng tên cùng lúc → rủi ro thấp. Nhưng nếu sau này thêm parallel module hoặc nested dispatcher → bug sẽ lộ.

**Hướng sửa**: lưu path đầy đủ (liên quan `relative-path`), match chính xác hơn bằng so sánh cuối chuỗi hoặc equality với context cha.

---

## Rủi ro tiềm ẩn (không phải bug nhưng cần chú ý)

### Secret hardcode
- `WEBHOOK_URL` trong `maestro_guardian.py` (constant đầu file).
- Bearer token `abc-build-dashboard-secret-2026` trong cả `maestro_guardian.py` (`update_checklist_api`) và `update_checklist.py`.

Đề xuất: chuyển sang env var / file config ngoài git.

### Không retry khi API lỗi
`update_checklist_api` chỉ `except Exception` và log. Mất cập nhật khi mạng chập. Cần retry exponential backoff.

### `ClosePopup` push vào stack gây noise
- Gọi từ TC bằng `runFlow: ../ClosePopup/CloseBadge.yaml`.
- Nếu Maestro log `Run app/ClosePopup/CloseBadge.yaml...` → push vào stack.
- Folder parse ra `ClosePopup` → không trong mapping → skip im lặng.
- Không gây crash nhưng tăng noise khi debug stack.

### iOS port vẫn có thể xung đột (race condition)
`find_free_port` check tại thời điểm gọi. Giữa lúc check và Maestro bind, process khác có thể chiếm port. Xác suất thấp nhưng không 0.

### Không có timeout cho Maestro process
`process.wait()` không có timeout. Nếu Maestro treo (vd device mất kết nối), guardian treo theo. Nên có `process.wait(timeout=N)` + kill.

### Current state: iOS app lists hầu hết bị comment
Trong `parallel_executor.py`: `IOS_APPS_DEVICE_1` và `IOS_APPS_DEVICE_2` hầu hết đang comment, chỉ giữ 1-2 app smoke test. Khi chạy production cần uncomment.
