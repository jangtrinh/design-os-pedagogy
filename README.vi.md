# DESIGN:OS Agent Teacher

![Không gian tri thức Agent Teacher](assets/pedagogy_hero_console_1789438819020.jpg)

Agent Teacher (`design-os-pedagogy`) gồm ba phần trong một repo Python: kho tri thức sư phạm mà mỗi bản ghi đều nêu rõ trạng thái duyệt, ứng dụng chạy trên máy để luyện một thao tác dạy với các tình huống phân số soạn sẵn, và khóa toán lớp 1 bằng tiếng Việt có chương trình kiểm tra đáp án. Không phần nào gọi mô hình ngôn ngữ.

Dự án còn ở giai đoạn đầu. Trong 117 bản ghi của kho, 106 bản chưa được duyệt, 11 bản đã đối chiếu nguồn và chưa bản nào được chuyên gia duyệt. Phần luyện dạy có 3 tình huống và chưa thử với giáo viên thật. Test đạt và liên kết sạch không chứng minh cách dạy có hiệu quả.

Miễn phí, công khai mã nguồn ([PolyForm Shield 1.0.0](LICENSE)). [English](README.md) · [Trang tài liệu](https://jangtrinh.github.io/design-os-pedagogy/)

## Bắt đầu nhanh

Ứng dụng luyện dạy và `scripts/self_check.py` chỉ cần thư viện chuẩn của Python. Các công cụ registry, coverage, khóa học và xuất bản cần thêm hai package trong `requirements.txt` (PyYAML và markdown-it-py). Cần Python 3.10 trở lên.

```bash
git clone https://github.com/jangtrinh/design-os-pedagogy.git
cd design-os-pedagogy

# Mở ứng dụng luyện dạy (in ra địa chỉ trên máy; --port 0 chọn cổng trống, mặc định là 8876)
python3 run_rehearsal.py --port 0

# Các công cụ đọc kho tri thức và khóa học
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -B tools/knowledge_registry.py
.venv/bin/python -B tools/knowledge_coverage.py --stage S2
.venv/bin/python -B tools/course_audit.py courses/vi-vn-grade-1-math
```

[Thư mục chạy trên máy](docs/local-workspace.md) hướng dẫn cách nhận ra đúng bản checkout và tìm bằng chứng kiểm thử.

## Trong repo có gì

| Phần | Vị trí | Trạng thái |
| :--- | :--- | :--- |
| Kho tri thức | `00-system` đến `90-agent-runtime`, xem [bản đồ tổng quan](00-navigation/MOC-Master.md) | 117 bản ghi, 376 liên kết, registry báo 0 lỗi. Phần lớn chưa duyệt |
| Ứng dụng luyện dạy | [`rehearsal/`](rehearsal/), [`run_rehearsal.py`](run_rehearsal.py) | Đã chạy được. 3 tình huống phân số tiếng Việt |
| Khóa toán lớp 1 | [`courses/vi-vn-grade-1-math/`](courses/vi-vn-grade-1-math/) | Kiểm tra đạt. Trạng thái `draft-for-teacher-review` |
| Quy trình xuất bản | [`tools/pedagogy_pipeline.py`](tools/pedagogy_pipeline.py) | Đã chạy được. Bản nháp giữ trạng thái `unreviewed` |
| Tutor runtime | [`90-agent-runtime/`](90-agent-runtime/) | Mới có đặc tả, chưa xây dựng |

## Luyện dạy

Bạn đóng vai giáo viên. Một học sinh lớp 6 mô phỏng đưa ra câu trả lời, bạn chọn bước tiếp theo và viết lời mình sẽ nói. Ứng dụng có 3 tình huống soạn sẵn trong [`rehearsal/data/fractions.vi.json`](rehearsal/data/fractions.vi.json): "Mẫu số lớn hơn" (so sánh độ lớn), "Đáp án đúng nói lên điều gì?" (lý do phía sau một đáp án đúng) và "Ký hiệu và lời giải thích". Mỗi tình huống đi qua 8 bước: Tìm dấu hiệu, Đặt giả thuyết, Thử cách dạy, Kiểm tra lại, Nhìn lại, Chuyển giao, Phản tư, Hoàn thành.

![Màn hình chọn một trong ba tình huống phân số](docs/images/readme/rehearsal-cases.png)

![Màn hình một phiên luyện dạy đang diễn ra](docs/images/readme/rehearsal-session.png)

- Lời học sinh và phản hồi đi theo các nhánh soạn sẵn. Câu chữ bạn tự viết được lưu nhưng không chấm.
- Phiên được lưu bằng SQLite tại `.data/rehearsal.sqlite3`, hoặc trong thư mục truyền qua `--data-dir`. Bên trong repo, ứng dụng chỉ nhận `.data` và thư mục con của nó. Phiên giữ lịch sử revision, xử lý yêu cầu gửi trùng, mở lại được, phát lại được và xuất ra Markdown hoặc JSON. Danh sách hiện 100 phiên gần nhất; phiên cũ hơn vẫn mở được bằng địa chỉ đã biết.
- Mỗi phiên ghi lại phiên bản và fingerprint của bộ tình huống. Khi bộ tình huống đổi, phiên cũ vẫn xem và xuất được nhưng không làm tiếp được.
- Đây là dịch vụ một người dùng trên máy của bạn, không phải hệ thống nhiều tài khoản. Ứng dụng không chứng nhận năng lực giảng dạy.

Hành vi đầy đủ nằm trong [`docs/rehearsal-contract.md`](docs/rehearsal-contract.md).

## Kho tri thức

Bắt đầu tại [bản đồ tổng quan](00-navigation/MOC-Master.md). Mỗi bản ghi là một file Markdown có phần đầu YAML.

| Khu vực | Nội dung |
| :--- | :--- |
| `00-system` | Ontology, schema, chính sách bằng chứng và quy ước soạn thảo |
| `10-foundations`, `20-stages` | Nền tảng, và hướng dẫn theo giai đoạn giáo dục S0 đến S7 |
| `30-pedagogy`, `40-disciplines` | Phương pháp, đánh giá và thực hành theo môn |
| `50-practice-library`, `60-evidence` | Tình huống, hồ sơ nguồn (30 bản), nhận định và ước lượng |
| `70-capabilities`, `80-professor-development` | Năng lực dạy CAP-01 đến CAP-06, và phát triển nghề nghiệp |
| `90-agent-runtime` | Đặc tả runtime, prompt và đề xuất đánh giá |

`tools/knowledge_registry.py` kiểm tra metadata, ID chuẩn, alias tường minh và kiểu liên kết. Hiện công cụ báo 117 bản ghi, 376 liên kết, 0 lỗi, 0 liên kết chưa giải được và 62 cảnh báo ở bản ghi cũ. `tools/knowledge_coverage.py` lọc theo giai đoạn, trục (AX-01 đến AX-08) hoặc năng lực; công cụ chỉ nêu trạng thái duyệt, không cấp trạng thái đó.

Giai đoạn giáo dục (S0 đến S7), mức hỗ trợ của AI (AL0 đến AL7) và năng lực dạy là ba thuộc tính khác nhau. Ví dụ soạn sẵn không phải kết quả quan sát trong lớp học.

## Khóa toán lớp 1

[`courses/vi-vn-grade-1-math/`](courses/vi-vn-grade-1-math/) là khóa toán lớp 1 viết theo Chương trình giáo dục phổ thông 2018: 35 tuần, mỗi tuần 3 tiết, tổng cộng 105 tiết và 24 mục tiêu học tập. `tools/course_audit.py` tính lại 111 đáp án, so 85 đề bài đã in và 50 đáp án phần luyện tập với đáp án gốc, đếm 14 nhiệm vụ quan sát và kiểm tra độ phủ các mạch nội dung (số 84 tiết, hình học 16 tiết, trải nghiệm 5 tiết). `tools/render_course.py` chuyển dữ liệu đã kiểm tra thành tài liệu Markdown cho giáo viên. Khóa học là bản nháp chờ giáo viên duyệt và chưa được dạy thử. Xem [`docs/course-audit.md`](docs/course-audit.md).

## Thêm một module vào kho

Công cụ xuất bản chạy trên macOS và Linux vì dùng khóa file POSIX. Xem trước route, ID và các mục bắt buộc; bước này không ghi file:

```bash
.venv/bin/python -B tools/pedagogy_pipeline.py "Fraction teaching routine" --stage S2 --archetype methods --dry-run
```

Soạn module theo đúng các mục đó rồi import:

```bash
.venv/bin/python -B tools/pedagogy_pipeline.py "Fraction teaching routine" --stage S2 --archetype methods --input /path/to/module.md
```

Đọc lại `module.md`, `moc.md` và `manifest.json` trong thư mục được in ra. Thay `DRAFT_ID` bằng tên thư mục đó rồi áp dụng:

```bash
.venv/bin/python -B tools/pedagogy_pipeline.py --apply .pedagogy-drafts/DRAFT_ID
```

Module luôn giữ `unreviewed`; import thành công không có nghĩa là nội dung đã được nghiệm thu. File đích đã tồn tại, bản nháp bị sửa hoặc mục lục đã đổi đều làm lệnh dừng lại và báo xung đột. Tên file nhận Unicode; truyền `--id` bằng ASCII khi cần. Công cụ chỉ gọi chương trình bên ngoài khi bạn chọn bằng `--provider`, và không tự add, commit hay push.

Nếu việc áp dụng bị ngắt giữa chừng, kiểm tra trước rồi hoàn tất:

```bash
.venv/bin/python -B tools/pedagogy_pipeline.py --inspect-publication
.venv/bin/python -B tools/pedagogy_pipeline.py --recover-publication
```

Giữ nguyên journal, bản nháp và file tạm; không xóa chúng để ép áp dụng. [`docs/publication.md`](docs/publication.md) mô tả đầy đủ quy trình phục hồi.

## Kiểm tra

```bash
python3 scripts/self_check.py                    # đủ file, manifest và phiên bản khớp nhau
.venv/bin/python -B -m unittest discover -s tests # toàn bộ test
.venv/bin/python -B tools/knowledge_registry.py
.venv/bin/python -B tools/verify_links.py
.venv/bin/python -B tools/course_audit.py courses/vi-vn-grade-1-math
```

Test dùng kho và cơ sở dữ liệu tạm riêng. `verify_links.py` kiểm tra đường dẫn, anchor và các liên kết GitHub trỏ về chính repo này; công cụ không tải gì từ mạng và không kiểm tra nguồn có thật sự ủng hộ nhận định hay không. [CI](.github/workflows/ci.yml) chạy đúng các lệnh trên cho mỗi pull request, với Python 3.10 và 3.14. [`docs/implementation-status.md`](docs/implementation-status.md) ghi vị trí bằng chứng của từng phần.

## Dùng từ một agent

Repo có sẵn plugin manifest cho Claude Code, Codex, Factory và `.agents`, kèm lệnh `/doctor`:

```text
/plugin marketplace add jangtrinh/design-os-pedagogy
/plugin install design-os-pedagogy@design-os-pedagogy
```

[Skill](skills/design-os-pedagogy/SKILL.md) chỉ cho agent biết việc nào cần đọc file nào và chạy lệnh nào. Prompt và lệnh để sao chép nằm trong [cookbook](docs/cookbook.md).

## Giới hạn

- 106 trong 117 bản ghi chưa được duyệt và chưa bản nào được chuyên gia duyệt. Grade cũ hoặc cờ `validated` không thay cho việc duyệt.
- Phần luyện dạy chỉ có phân số, bằng tiếng Việt, với 3 tình huống. Chưa thử với giáo viên hay người học thật; xem [`docs/fraction-pilot.md`](docs/fraction-pilot.md).
- Câu trả lời tự viết được lưu, không được đánh giá.
- Tutor runtime trong `90-agent-runtime` là đặc tả.
- Công cụ xuất bản ghi hai file lần lượt, không phải một giao dịch nguyên tử.

## DESIGN:OS

Agent Teacher là một trong các công cụ DESIGN:OS. Các công cụ khác: [Studio](https://github.com/jangtrinh/design-os-studio), [CLI](https://github.com/jangtrinh/design-os), [Bridge](https://github.com/jangtrinh/design-os-figma-plugin), [SVG Animation](https://github.com/jangtrinh/design-os-svg-animation), [3D Blender](https://github.com/jangtrinh/design-os-3d-blender), [Knowledge Builder](https://github.com/jangtrinh/design-os-knowledge-builder) và [mcp-bridge-go](https://github.com/jangtrinh/mcp-bridge-go). Xem thêm tại [jangtrinh.github.io](https://jangtrinh.github.io/).

Nhật ký thay đổi: [CHANGELOG.md](CHANGELOG.md) · Mục lục cho AI agent: [llms.txt](llms.txt) · Hình ảnh nhận diện: [ART-DIRECTION.md](ART-DIRECTION.md)

## Đóng góp và giấy phép

- [CONTRIBUTING.md](CONTRIBUTING.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [SECURITY.md](SECURITY.md) · [PRIVACY.md](PRIVACY.md)
- [PolyForm Shield 1.0.0](LICENSE). Bạn được dùng và sửa miễn phí, kể cả cho dự án có trả tiền của khách hàng; không được bán lại hoặc dùng repo này để làm sản phẩm cạnh tranh.

Tác giả: [Jang Trịnh](https://www.jang.work/?utm_source=github&utm_medium=readme&utm_campaign=design-os-pedagogy). Dự án, case study và bài viết khác tại [jang.work](https://www.jang.work/?utm_source=github&utm_medium=readme&utm_campaign=design-os-pedagogy).
