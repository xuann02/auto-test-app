---
scope: Kiến trúc tổng thể, tech stack, cấu trúc thư mục, entry chain, cách chạy
when_to_read: Hiểu toàn cảnh repo trước khi modify. Skip nếu chỉ sửa 1 YAML lẻ
last_verified: 2026-04-22
---

# Kiến trúc tổng thể

## TL;DR
Maestro (YAML) + JS (logic động) + Python (orchestrator). Python guardian bọc ngoài `maestro` CLI, stream stdout, mapping flow → checklist module, push kết quả lên REST API + Discord. `parallel_executor` chạy song song 2 device.

## Tech stack

| Lớp | Công nghệ | Vai trò |
|---|---|---|
| UI automation | [Maestro](https://maestro.mobile.dev/) (YAML) | flow chính |
| Logic động | JavaScript (qua `runScript`/`evalScript`) | random, đếm, điều kiện dừng |
| Orchestrator | Python 3 | bọc Maestro CLI, stream & parse output |
| Reporting | Discord webhook + REST API `auto-build.abc-elearning.org` | thông báo + checklist |

## Cấu trúc thư mục

```
auto-test-app1/
├── GEMINI.md                   # chỉ dẫn ngôn ngữ + overview gốc
├── run_once.yaml               # Entry Maestro: clearState + launchApp + gọi appModul
├── appModul.yaml               # Orchestrator: gọi 11 module test
│
├── app/                        # Test modules (mỗi folder ≈ 1 module checklist)
│   ├── Onboarding/  TC01 (không có dispatcher)
│   ├── Daily/       TC01–05 + dailyChallenge.yaml (dispatcher)
│   ├── Study/       TC01–04 + study.yaml
│   ├── Audio/       TC01 (không có dispatcher)
│   ├── Passing/     TC* + passing.yaml
│   ├── Diagnostic/  TC* + diagnostic.yaml
│   ├── Practice/    TC* + practice.yaml
│   ├── Final/       TC* + final.yaml
│   ├── Custom/      TC01–05 + custom.yaml
│   ├── Arena/       TC01–03 + arena.yaml
│   ├── Token/       TC01 (không có dispatcher)
│   ├── Login/       (có mapping checklist, bị comment trong appModul.yaml)
│   └── ClosePopup/  sub-flow dùng chung để tắt popup
│
├── maestro_guardian.py         # Runner 1 app × 1 device
├── parallel_executor.py        # Song song 2 device (threading)
├── update_checklist.py         # Utility standalone gọi API
│
├── outputs/<device_safe>/      # Maestro --test-output-dir
└── debug/<device_safe>/        # Maestro --debug-output
```

## Entry chain (invariant)

```
parallel_executor.py
  └─ subprocess → maestro_guardian.py
       └─ subprocess → maestro CLI
            └─ run_once.yaml
                 └─ runFlow → appModul.yaml
                      └─ 11× runFlow → app/<Module>/<module>.yaml (dispatcher)
                           └─ runFlow (optional:true) → app/<Module>/TCxx.yaml
                                ├─ runScript → *.js
                                └─ runFlow → app/ClosePopup/*.yaml
```

Ngoại lệ: `Onboarding/TC01.yaml`, `Audio/TC01.yaml`, `Token/TC01.yaml` được gọi **trực tiếp** từ `appModul.yaml`, không qua dispatcher.

## Cách chạy

```bash
# 1 app × 1 device (debug)
python3 maestro_guardian.py <APP_ID> <DEVICE_ID>

# Song song Android
python3 parallel_executor.py android     # cần emulator-5554 + emulator-5556

# Song song iOS
xcrun simctl boot "<name>"               # boot trước
xcrun simctl list devices booted         # xác nhận UDID
python3 parallel_executor.py ios
```

Device IDs và app lists: xem `parallel_executor.py` (constants đầu file).

## Quy ước phát triển

- **Modularization**: tách flow lớn thành YAML nhỏ tái dùng được.
- **Dynamic logic**: dùng JS khi cần random hoặc rẽ nhánh phức tạp.
- **State**: truyền qua `output.<key>` trong JS, đọc bằng `${output.<key>}` trong YAML.
- **Assertion**: `assertVisible` / `assertNotVisible` trước action quan trọng.
- **Optional**: `optional: true` cho action/flow có thể không tồn tại trên mọi app.
- **Naming**: test case đặt tên `TC01.yaml`, `TC02.yaml`, ...
