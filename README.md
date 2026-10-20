# Việt hóa Phasmophobia

Bản việt hóa cho Phasmophobia, thay slot ngôn ngữ Catalan bằng tiếng Việt, kèm model nhận diện giọng nói tiếng Việt.

## Yêu cầu

- Windows.
- Bản Phasmophobia hợp lệ của bạn. Repo này không chứa file nào của game.
- File `resources.assets` đã việt hóa, đặt tại `out\resources.assets` cạnh trình cài đặt.
- Micro được đặt làm thiết bị mặc định của Windows nếu muốn dùng nhận diện giọng nói.

## Cài đặt

1. Giữ `CaiDat-VietHoa-Phasmophobia.exe` và thư mục `speech\Catalan` ở cùng một chỗ.
2. Mở `CaiDat-VietHoa-Phasmophobia.exe`, kiểm tra đường dẫn game, rồi bấm **Cài đặt Việt hóa**.
   Trình cài đặt sao lưu `resources.assets` gốc thành `resources.assets.orig` và thư mục `Catalan` gốc thành `Catalan.orig` trước khi thay.
3. Trong game, vào **Options > Other > Language** và chọn **Catalan**. Nếu có mục **Text**, chọn Catalan ở đó nữa.
4. Khởi động lại game.

Tên hiển thị trong menu có thể vẫn là "Catalan". Đây là bình thường.

## Khôi phục bản gốc

Mở trình cài đặt và bấm **Khôi phục bản gốc**. Trình cài đặt sẽ trả lại cả `resources.assets` và thư mục `Catalan` gốc.

## Lưu ý

- **Font**: các ký tự tiếng Việt (ơ ư đ ạ ế ụ ...) phải có trong font TextMeshPro của ngôn ngữ này. Chưa kiểm chứng được. Nếu trong game hiện ô vuông thì font cần được thay.
- **Giọng nói**: model là Vosk `vosk-model-small-vn-0.4`, độ chính xác còn hạn chế (WER khoảng 15.7% trên bộ test của model). Các câu thoại giọng nói đã được dịch nhưng có thể không nhận diện hết.
- **Câu đố búp bê Alan Wake** (`AlanWake_DollPuzzle_Poem1-3`) được giữ nguyên tiếng Anh để không làm sai manh mối.
- **Khi game cập nhật**, file `resources.assets` sẽ bị ghi đè. Sau khi cập nhật, chạy lại trình cài đặt hoặc khôi phục bản gốc trước khi cài lại.
- **Online**: bản này dùng cách OnlineFix / app id giả. Sửa file game có thể gây lỗi khi chơi online. Hãy tự cân nhắc trước khi dùng.

## Giấy phép

- Code và bản dịch trong repo này: [Giấy phép MIT](LICENSE).
- Model giọng nói trong `release\speech\Catalan`: Apache License 2.0, xem [release/speech/NOTICE.md](release/speech/NOTICE.md).
- Phasmophobia và các tài sản của game thuộc về chủ sở hữu tương ứng và không nằm trong giấy phép của repo này.
