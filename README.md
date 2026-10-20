# Công cụ Việt hóa Phasmophobia

Làm việc trên `Phasmophobia_Data\resources.assets` của game nằm tại
`D:\Games\Phasmophobia v0.19.0.0 Online`.

## Phát hiện

- Chữ trên giao diện nằm trong TextAsset `localisation` (path_id 3672) của `resources.assets`.
- Đó là file CSV: 2433 khóa, mỗi ngôn ngữ một cột.
- Các slot ngôn ngữ được cố định bởi enum `LocalisationSystem.<lang>` (IL2CPP dump, `tools/il2cpp/dump.cs`):
  English=0 ... Catalan=26 (cột `ca`), LATAMSpanish=27 (cột `mx`). Không có slot tiếng Việt.
- Quyết định: **slot tiếng Catalan (`ca`) được thay bằng tiếng Việt**.

## Quy trình

1. `extract.py` ghi asset localisation ra `extracted/localisation.bin`.
2. `gen_batches.py` ghi các lô văn bản tiếng Anh vào `batches/` (nguồn dịch).
3. Bản dịch nằm trong `translations/vi_00.tsv` ... `vi_06.tsv` (`ID<TAB>Tiếng Việt`, `\n` = xuống dòng).
4. `build_csv.py` ánh xạ bản dịch vào cột `ca` theo ID (lần xuất hiện thứ k ứng với dòng thứ k, vì một số khóa bị lặp), kiểm tra số dấu xuống dòng khớp với bản gốc, kiểm tra không có cột nào khác bị thay đổi, rồi ghi `out/localisation_vi.csv`.
5. `repack.py out/localisation_vi.csv` ghi ra `out/resources.assets`.
6. `install.ps1` sao lưu file gốc và copy `out/resources.assets` vào game. `install.ps1 -Restore` khôi phục file gốc. **Chưa chạy.**

## Trạng thái

- Đã dịch và áp dụng đủ 2433 chuỗi. 0 lỗi lệch số dòng. 0 ô bị thay đổi ngoài ý muốn.
- Kiểm tra đọc lại `out/resources.assets`: chữ tiếng Việt đọc đúng từ cột `ca`.

## Hạn chế và chưa kiểm chứng

- **Font**: các ký tự tiếng Việt (ơ ư đ ạ ế ụ ...) phải có trong font TextMeshPro mà ngôn ngữ này dùng. Chưa kiểm chứng: không đọc được font asset (bản build IL2CPP, không có typetree). Cần kiểm tra trong game. Nếu hiện ô vuông thì phải thay font.
- **Tên ngôn ngữ trong menu**: tên hiển thị của slot này có thể được ghi cứng trong code, nên vẫn có thể hiện "Catalan". Chưa kiểm chứng.
- **Nhận diện giọng nói**: model trong `release/speech/Catalan/` là model Vosk tiếng Việt `vosk-model-small-vn-0.4`, được đặt vào slot Catalan (xem `release/speech/NOTICE.md`). Độ chính xác còn hạn chế (WER khoảng 15.7% trên bộ test của model). Các câu thoại giọng nói đã được dịch nhưng có thể không nhận diện hết.
- **Các bài thơ trong câu đố búp bê Alan Wake** (`AlanWake_DollPuzzle_Poem1-3`) được giữ nguyên tiếng Anh để không làm sai manh mối.
- Khi game cập nhật, `resources.assets` sẽ bị ghi đè. Hãy chạy lại `repack.py` sau mỗi lần cập nhật.
- Bản này dùng cách OnlineFix / app id giả. Sửa file game có thể gây lỗi khi chơi online.

## Yêu cầu

Repo này không chứa file nào của game. Để tạo `out/resources.assets`, bạn cần có bản Phasmophobia hợp lệ của riêng mình. Chạy quy trình ở trên để tạo file đó trên máy bạn.

## Giấy phép

- Code và bản dịch trong repo này: [Giấy phép MIT](LICENSE).
- Model giọng nói trong `release/speech/Catalan/`: Apache License 2.0, xem [release/speech/NOTICE.md](release/speech/NOTICE.md).
- Phasmophobia và các tài sản của game thuộc về chủ sở hữu tương ứng và không nằm trong giấy phép của repo này.
