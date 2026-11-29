# Việt hóa Phasmophobia

Bản việt hóa cho Phasmophobia, thay slot ngôn ngữ Catalan bằng tiếng Việt, kèm model nhận diện giọng nói tiếng Việt.

## Yêu cầu

- Windows.
- Bản Phasmophobia hợp lệ của bạn. Repo này không chứa file nào của game.
- Khoảng 1.2 GB dung lượng trống tạm thời khi cài.
- Micro được đặt làm thiết bị mặc định của Windows nếu muốn dùng nhận diện giọng nói.

## Cài đặt

1. Giữ `CaiDat-VietHoa-Phasmophobia.exe` và thư mục `speech\Catalan` ở cùng một chỗ (cả thư mục `release`). Thiếu thư mục `speech` thì trình cài đặt báo lỗi và không đụng vào game. Máy không cần cài thêm gì.
2. Mở `CaiDat-VietHoa-Phasmophobia.exe`, bấm **Chọn...** để trỏ đúng thư mục game (thường là `C:\Program Files (x86)\Steam\steamapps\common\Phasmophobia`), rồi bấm **Cài đặt Việt hóa**. Windows SmartScreen hoặc antivirus có thể cảnh báo vì exe chưa được ký số: chọn **More info > Run anyway**.
   Trình cài đặt tự tạo bản việt hóa từ `resources.assets` gốc, sao lưu file gốc thành `resources.assets.orig` và thư mục `Catalan` gốc thành `Catalan.orig` trước khi thay.
3. Trong game, vào **Options > Other > Language** và chọn **Catalan**. Nếu có mục **Text**, chọn Catalan ở đó nữa.
4. Khởi động lại game.

Tên hiển thị trong menu có thể vẫn là "Catalan". Đây là bình thường.

## Khi cài đặt bị lỗi

Trình cài đặt hiện hộp thoại báo lỗi và lưu chi tiết vào `viethoa-loi.log` cạnh file exe (hoặc trong thư mục Temp nếu không ghi được). Khi cần hỗ trợ, hãy gửi kèm file này.

## Khôi phục bản gốc

Mở trình cài đặt và bấm **Khôi phục bản gốc**. Trình cài đặt sẽ trả lại cả `resources.assets` và thư mục `Catalan` gốc. Các file sao lưu (`resources.assets.orig`, `Catalan.orig`) được dùng để khôi phục nên không còn lại trong thư mục game, không tốn thêm dung lượng.

## Lưu ý

- **Font**: các ký tự tiếng Việt (ơ ư đ ạ ế ụ ...) phải có trong font TextMeshPro của ngôn ngữ này. Chưa kiểm chứng được. Nếu trong game hiện ô vuông thì font cần được thay.
- **Giọng nói**: model là Vosk `vosk-model-small-vn-0.4`, độ chính xác còn hạn chế (WER khoảng 15.7% trên bộ test của model). Các câu thoại giọng nói đã được dịch nhưng có thể không nhận diện hết.
- **Câu đố búp bê Alan Wake** (`AlanWake_DollPuzzle_Poem1-3`) được giữ nguyên tiếng Anh để không làm sai manh mối.
- **Khi game cập nhật**, file `resources.assets` bị ghi đè nên bản việt hóa mất. Chạy lại trình cài đặt: nó nhận ra game đã đổi file và tự làm mới bản sao lưu. Các chuỗi mới mà bản cập nhật thêm vào chỉ được dịch khi repo có bản dịch tương ứng, nếu không sẽ hiện tiếng Catalan.

## Giấy phép

- Code và bản dịch trong repo này: [Giấy phép MIT](LICENSE).
- Model giọng nói trong `release\speech\Catalan`: Apache License 2.0, xem [release/speech/NOTICE.md](release/speech/NOTICE.md).
- Phasmophobia và các tài sản của game thuộc về chủ sở hữu tương ứng và không nằm trong giấy phép của repo này.
