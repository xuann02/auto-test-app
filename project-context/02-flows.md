---
scope: Cách Maestro flow hoạt động trong repo này
when_to_read: Làm việc với file YAML trong `app/` hoặc `*.js` kèm theo
last_verified: 2026-04-22
---

# Cách các flow hoạt động

## TL;DR
4 cấp: `run_once` → `appModul` → `<module>.yaml` (dispatcher) → `TCxx.yaml`. Dispatcher dùng `optional: true` để 1 TC fail không chết module. Truyền tham số qua `env:` (cha→con) và `output.<key>` (JS→YAML cùng flow). 3 pattern JS: random rẽ nhánh, random đáp án, điều kiện dừng vòng lặp.

## Hierarchy (invariant)

```
run_once.yaml                       Entry, nhận APP_ID từ CLI
  │ runFlow + env: APP_ID
  ▼
appModul.yaml                       Orchestrator, gọi 11 module tuần tự
  │ runFlow + env: appId
  ▼
app/<Module>/<module>.yaml          Dispatcher (nếu có), gọi TC với optional:true
  │ runFlow + env: appId
  ▼
app/<Module>/TCxx.yaml              Test case cụ thể
  │
  ├─ runScript → *.js               Logic động
  └─ runFlow → ClosePopup/*.yaml    Đóng popup chen ngang
```

## Vai trò từng lớp

**`run_once.yaml`** — entry của Maestro: `clearState` + `launchApp` + `runFlow appModul.yaml` với `env APP_ID`.

**`appModul.yaml`** — orchestrator gọi tuần tự 11 module. Mỗi `runFlow` truyền `env: appId`.

**`<module>.yaml`** (dispatcher) — gọi tuần tự các `TCxx.yaml` bằng **đường dẫn tương đối** `./TCxx.yaml` với `optional: true`. Xem ví dụ: `app/Daily/dailyChallenge.yaml`.

**`TCxx.yaml`** — test case độc lập: tự `launchApp` lại đầu flow, điều hướng đến màn cần test, dùng `assertVisible` trước action quan trọng.

## Truyền tham số

| Kênh | Chiều | Cú pháp | Ví dụ |
|---|---|---|---|
| `env` | YAML cha → YAML/JS con | khai ở `runFlow`/`runScript` | `env: { total: ${output.total} }` |
| `output` | JS → YAML cùng flow | JS gán `output.key`; YAML đọc `${output.key}` | `output.choice = r` → `${output.choice}` |
| `maestro.copiedText` | `copyTextFrom` → JS | có giá trị sau khi `copyTextFrom` chạy | `output.copiedText = maestro.copiedText` |

**Invariant**: biến từ `env` có thể không tồn tại trong JS → dùng `typeof var !== 'undefined'` trước khi đọc (xem `app/Daily/randomAnswer.js`).

## 3 pattern JavaScript

### a) Random rẽ nhánh
File: `app/Onboarding/randomChoice.js`
```js
output.choice = Math.floor(Math.random() * 4);
```
YAML dùng: `when: { true: ${output.choice == 0} }`.

### b) Random đáp án thông minh
File: `app/Daily/randomAnswer.js`
- Input: `output.total` (số đáp án), `output.hasMultiple`, `output.copiedText` (text "Chosen answers: 0/N").
- Nếu multiple: parse `N` từ text, giới hạn `required = min(N, total)`.
- Fisher-Yates shuffle index, trả ra `output.idx0`, `output.idx1`, ...
- YAML tap tuần tự: `tapOn: { id: "mst-Answer.*", index: ${output["idx" + output.current]} }`.

### c) Điều kiện dừng vòng lặp
Files: `app/Study/init_topics.js`, `collect_topics.js`, `check_stop.js`
- Mỗi vòng scroll, copy topics, đẩy vào `output.topics`.
- `check_stop.js`: nếu `topics.length` không tăng → `output.stop = true`.
- YAML: `repeat while: { true: ${output.stop != true} }`.

## Pattern vòng lặp game

Xem full ví dụ: `app/Daily/TC02.yaml` (vòng loop trong daily challenge).

Cấu trúc:
```yaml
- repeat:
    while: { visible: "Next" }         # còn Next = còn câu
    commands:
      - scrollUntilVisible: ...        # đảm bảo đáp án đã render
      - (đếm số đáp án bằng repeat times:7 + visible check)
      - (copy "Chosen answers: 0/N" nếu multiple)
      - runScript: randomAnswer.js     # tính idx cần tap
      - (tap các đáp án theo idx0, idx1, ...)
      - runFlow: ../ClosePopup/CloseBadge.yaml
      - tapOn: "Next"
```

## Cơ chế kháng lỗi

| Kỹ thuật | Vai trò | Ví dụ |
|---|---|---|
| `optional: true` trên `runFlow` | 1 TC fail không chết module | mọi dispatcher `<module>.yaml` |
| `optional: true` trên action | action không bắt buộc element xuất hiện | `tapOn: { text: Skip, optional: true }` |
| `when: { visible: X }` | chỉ chạy khi thấy element | `Onboarding` check popup Log In |
| `when: { true: ${...} }` | rẽ nhánh theo biến JS | `Onboarding` theo `output.choice` |
| `runFlow: ClosePopup/*.yaml` | đóng popup chen ngang | `Daily/TC02.yaml` sau mỗi câu |
| `launchApp` đầu TC | TC độc lập với state TC trước | hầu hết `TCxx.yaml` |
| `scrollUntilVisible` trước `tapOn` | tránh element off-screen | trước khi tap đáp án |

## Đường dẫn flow — lưu ý với guardian

Dispatcher gọi TC bằng **đường dẫn tương đối** `./TCxx.yaml`. Ảnh hưởng đến parser của `maestro_guardian.py` khi bóc tách folder để map checklist → xem `05-known-issues.md` (Bug relative-path).
