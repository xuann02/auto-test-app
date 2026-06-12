---
scope: Chi tiết 2 script Python chính — maestro_guardian.py và parallel_executor.py
when_to_read: Sửa logic port allocation, stdout parsing, flow tracking, threading
last_verified: 2026-04-22
---

# Guardian & Parallel Executor

## TL;DR
`maestro_guardian.py` chạy 1 app × 1 device: cấp port theo hash device_id, spawn `maestro test`, stream stdout char-by-char (vì Maestro dùng `\r` cho spinner), maintain stack `active_flows`, gọi API checklist PASS/FAIL dựa vào folder của flow. `parallel_executor.py` spawn 2 thread, mỗi thread chạy guardian cho danh sách app riêng trên device riêng.

---

## `maestro_guardian.py`

### Trách nhiệm (theo thứ tự thực thi)
1. `prepare_dirs()` — xóa + tạo lại `outputs/<safe>/` và `debug/<safe>/`.
2. `get_unique_port()` + `get_maestro_port()` — cấp port không trùng.
3. Build command `maestro --device ... test run_once.yaml` tùy iOS/Android.
4. `Popen` + đọc `stdout` từng ký tự, flush khi gặp `\n` hoặc `\r`.
5. Với mỗi line: chạy 3 detector (start flow / crash / end flow PASS).
6. Gọi `update_checklist_api()` + `send_notification()` theo detector.
7. Tổng kết cuối: Discord message PASS/FAIL + list flow_results.

### Phát hiện platform

Hàm `is_ios_device()` — regex UUID format `^[A-F0-9]{8}-[A-F0-9]{4}-...-...-[A-F0-9]{12}$`.
- Match → iOS (UDID simulator).
- Không match → Android (vd `emulator-5554`).

### Port allocation (invariant)

Constants `PORT_RANGES` trong đầu file:

| Range name | Dải | Dùng cho |
|---|---|---|
| `ios_driver` | 8000–8499 | `--driver-host-port` (XCTest driver) |
| `android_driver` | 7000–7499 | `--driver-host-port` (Android driver) |
| `maestro_grpc` | 9000–9499 | `--port` (gRPC, chỉ iOS) |

Thuật toán (hàm `_hash_device_id`, `find_free_port`, `get_unique_port`, `get_maestro_port`):
1. `preferred = range_min + md5(device_id) % range_size` — cùng device → cùng port.
2. Nếu `preferred` bận → dò lên đến max, rồi dò xuống từ min.

### Lệnh Maestro

Trong hàm `run_maestro()`:

**Android**:
```
maestro --device <id> --driver-host-port <port> test \
    -e APP_ID=<app> -e DEVICE_ID=<id> \
    --test-output-dir outputs/<safe> --debug-output debug/<safe> \
    --flatten-debug-output run_once.yaml
```

**iOS** (thêm `--port <grpc>` trước `test`): 1 instance iOS cần **3 thứ khác nhau**: `--device`, `--port`, `--driver-host-port`. Nếu port trùng → lỗi `"only one gesture can be performed at a time"`.

Env vars: `PYTHONUNBUFFERED=1`, `ANDROID_SERIAL=<id>` (chỉ Android).

### Stream parsing — vì sao đọc char-by-char

Maestro dùng `\r` để cập nhật progress spinner tại chỗ. Dùng `readline()` sẽ block đến khi có `\n` → mất real-time. Code đọc từng ký tự, ghép `current_buffer`, flush khi gặp `\n` **hoặc** `\r`.

### 3 detector trong hàm `run_maestro()`

Tìm trong block `# 1.`, `# 2.`, `# 3.` của hàm:

**Detector 1 — Start flow** (block `# 1. Bắt đầu Flow`):
- Match khi line có `"Run"` + `".yaml..."`.
- Regex bóc flow path: `Run\s+([\w\./-]+\.yaml)`.
- Loại `run_once.yaml`, `appModul.yaml` khỏi stack.
- Push vào `active_flows` nếu top stack khác.

**Detector 2 — Crash** (block `# 2. Phát hiện lỗi Crash`):
- Match khi line chứa bất kỳ: `"No visible element found"`, `"Could not find"`, `"Assertion failed"`, `"Error:"`.
- Lấy `active_flows[-1]`, bóc folder, gọi `update_checklist_api(..., "FAIL")`.
- Gửi Discord **1 lần đầu** (biến `last_error_notified`) kèm screenshot.
- `active_flows.pop()`.

**Detector 3 — End flow PASS** (block `# 3. Kết thúc Flow`):
- Match khi line có `.yaml` + (`"COMPLETED"` hoặc `"✅"`).
- Iterate `active_flows` từ top xuống, tìm `target in line` đầu tiên.
- Gọi `update_checklist_api(..., "PASS")`, truncate stack đến index đó.

### Bóc folder từ flow path

Xem block "bóc folder" trong cả detector 2 và detector 3:
```python
parts = target.split("/")
folder = parts[-2] if len(parts) >= 2 else None
if folder == "app" and len(parts) >= 3: folder = parts[-3]
```

- `app/Daily/TC01.yaml` → folder `Daily` ✓
- `./TC01.yaml` → folder `.` ✗ (xem bug relative-path trong 05)

### Tổng kết cuối

Sau khi `process.wait()`:
- Nếu `returncode == 0` HOẶC stdout có `"appModul.yaml... COMPLETED"` → Discord PASS.
- Ngược lại và chưa gửi Discord error → gửi FAIL tổng kết.

### Constants chính (đầu file)

| Tên | Vai trò |
|---|---|
| `WEBHOOK_URL` | Discord webhook (hardcode, nên chuyển env var) |
| `CHECKLIST_MAPPING` | folder → module name cho API checklist → xem `04-checklist-api.md` |
| `APP_NAME_MAPPING` | override `app_id` → `app_name` cho URL API |
| `PORT_RANGES` | dải port iOS/Android driver + gRPC |

---

## `parallel_executor.py`

### Trách nhiệm
Chia app list thành 2 nhóm, spawn 2 thread. Mỗi thread chạy `subprocess.run("python3 maestro_guardian.py <app> <device>")` tuần tự cho từng app trong nhóm.

### Cấu hình device (constants đầu file)

| Biến | Mặc định | Ghi chú |
|---|---|---|
| `DEVICE_1` | `emulator-5554` | Android |
| `DEVICE_2` | `emulator-5556` | Android |
| `IOS_DEVICE_1` / `IOS_DEVICE_2` | UDID simulator | iOS, lấy bằng `xcrun simctl list devices booted` |
| `APPS_DEVICE_1` / `APPS_DEVICE_2` | list Android app_id | — |
| `IOS_APPS_DEVICE_1` / `IOS_APPS_DEVICE_2` | list iOS app_id | thiết kế chia đều ~33 app/device |

**Current state (2026-04-22)**: hầu hết iOS apps đang bị comment out, chỉ giữ 1-2 app để smoke test. Production cần uncomment.

### Flow chạy

```python
thread1 = threading.Thread(target=run_apps_on_device, args=(dev_1, list_1))
thread2 = threading.Thread(target=run_apps_on_device, args=(dev_2, list_2))
# start + join
```

`run_apps_on_device`: loop qua app list, `subprocess.run` guardian, fail app nào tiếp app đó (không dừng thread).

---

## `update_checklist.py`

Utility **độc lập** (không dùng trong guardian), chạy thủ công từ CLI:
```bash
python3 update_checklist.py <app_id> <module> <status>
# vd: python3 update_checklist.py com.sima.asvab learning pass
```

**Khác biệt so với guardian**: **không có** `APP_NAME_MAPPING` override → chỉ dùng `app_id.split('.')[-1].replace('test', '')`. Nếu gọi với `com.abc.aws`, script này sẽ gửi `app_name = "aws"` (thay vì `"saa-c03"` như guardian).
