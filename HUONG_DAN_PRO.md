# Threads Studio Pro

## Bản 2.9 — Lời đọc cho bài chữ-trong-ảnh

- File lời đọc hỗ trợ thêm kiểu đoạn `post_index` (0 = bài gốc): dùng khi nội dung thật của bài nằm trong ẢNH đính kèm còn caption trống hoặc chỉ là "?". App đọc đoạn viết sẵn cho đúng vị trí đó, bất kể chữ fetch được là gì.
- Cách cũ (khớp theo nội dung gốc) giữ nguyên; file mẫu cũ vẫn nhập bình thường.

## Bản 2.8 — File lời đọc có sẵn (Muse viết): app lấy comment gốc, đọc theo lời đọc trong file

- Quy trình mới: Muse săn bài và **viết sẵn lời đọc** cho từng comment (giữ nguyên văn, sửa chính tả + mở rộng viết tắt theo ngữ cảnh; tục viết tắt đọc theo chữ cái kiểu "vờ lờ / đờ mờ mờ"; tục viết rõ quá nặng thì che). Kết quả là 1 file JSON (`tool_thred_spoken_pack`) gồm link bài + cặp (comment gốc ↔ lời đọc).
- Trong app: tab Tạo video → nút **Nhập file lời đọc** → chọn file. Sau đó cứ thêm các link đó vào hàng đợi như thường: app vẫn lấy comment gốc từ Threads (thẻ chữ, avatar, media, số liệu là dữ liệu thật), nhưng đoạn nào khớp với file thì **đọc đúng lời đọc trong file** — file thắng cả từ điển lẫn AI tự sửa. Mở "Xem & chọn bình luận" cũng thấy sẵn lời đọc của file để kiểm tra.
- Comment nào Threads lấy về mà không có trong file (comment mới, khác chữ) thì dùng pipeline cũ bình thường. Nhật ký chạy job ghi rõ "Lời đọc có sẵn (file Muse): đã áp cho N đoạn".

## Bản 2.7 — HeyGen Turbo Free: điền sẵn tất cả, chỉ nhập key + chọn giọng

- Ở tab cấu hình API giọng đọc, chọn loại **HeyGen Turbo Free**: endpoint, model `heygen-voice-1-turbo-free` và header `X-Api-Key` đã điền sẵn. Bro chỉ cần **dán API key** rồi bấm **Tải list giọng HeyGen** — danh sách giọng public hiện thành list để chọn, chọn xong Voice ID tự điền. Lưu cấu hình là dùng như mọi giọng API khác (chọn ở Tạo hàng loạt / Hàng đợi).
- Model free của HeyGen **hết hạn sau 30/11/2026**; sau đó muốn chạy tiếp thì sửa Model thành `heygen-voice-1-turbo` (trả phí $4/1 triệu ký tự, cần nạp số dư). Danh sách giọng public hiện có 10 giọng, chưa có giọng gốc Việt — giọng quốc tế đọc tiếng Việt sẽ hơi lai, đổi lại chất giọng và biểu cảm tốt.
- Lưu ý: đừng sửa endpoint/header của cấu hình HeyGen — app ràng key theo đúng đích đã lưu, đổi là phải nhập lại key.

## Bản 2.6 — Sửa 'bt' theo ngữ nghĩa + lấy video thật qua og:video

- **Từ viết tắt đa nghĩa xét theo câu**: quy tắc đoán `bt` được viết lại theo ngữ cảnh — có chủ ngữ phía trước hoặc danh từ phía sau thì là **biết** ("T bt con tôm…" → "tao biết con tôm…"), ngữ cảnh "như/vẫn/rất… bt", "bt lắm/quá/thôi" thì là **bình thường**. Đây là tầng từ điển nội bộ; bật **AI tự sửa lời đọc** ở tab tạo video (ô mới, khỏi phải vào màn Duyệt) thì AI xét toàn câu cho mọi từ đa nghĩa, và hàng đợi sẽ ghi log rõ nếu đã bật AI mà chưa cấu hình.
- **Video đính kèm đứng yên**: nguyên nhân là khâu lấy bài chỉ bắt được *ảnh bìa* của video (trình phát Threads phát qua blob, trang bài không có sẵn file). Bản này thêm hai đường lấy file mp4 thật từ trang công khai: thẻ `og:video` và — đáng tin hơn — **trang nhúng `/embed` của bài** — HTML của nó chứa thẳng link mp4 (đã kiểm chứng với bài "con tôm" của @xx8gocthiphi: lấy được clip thật 13,4 giây, h264 + tiếng AAC). Nếu vẫn chỉ lấy được ảnh bìa, log của job sẽ ghi rõ "chỉ lấy được ảnh bìa — phần đó sẽ đứng yên" để biết đường thử lại thay vì xuất xong mới phát hiện.

## Bản 2.5 — Video đính kèm: giữ tiếng gốc + chạy hết clip

Trước đây video đính kèm chỉ có hình: tiếng gốc bị bỏ và clip bị cắt/lặp theo độ dài giọng đọc. Nay ô **Giữ tiếng gốc của video đính kèm (âm lượng vừa phải, chạy hết clip)** ở tab tạo video (mặc định bật, lưu được vào preset) điều khiển hai việc:

- **Tiếng gốc được trộn dưới giọng đọc** ở mức âm lượng vừa phải (35%) — giọng đọc vẫn là chính, tiếng clip giữ không khí. Clip không có rãnh tiếng thì bỏ qua như cũ.
- **Cảnh chứa clip được kéo dài bằng đúng độ dài clip** nếu clip dài hơn phần đọc, để clip chạy hết một lượt thay vì bị cắt giữa chừng. Clip ngắn hơn phần đọc vẫn lặp lại như trước. Giới hạn an toàn: một cảnh tối đa 300 giây phần clip (tham số `media_full_max` trong render) để clip dài hàng chục phút không nuốt trọn video; vượt giới hạn app ghi log rõ ràng.

Tắt ô này thì render quay lại đúng hành vi cũ: chỉ hình, độ dài cảnh theo giọng đọc.

## Bản 2.4 — AI sửa chính tả & viết tắt (API free)

Trong **Duyệt comment & sửa lời đọc** có thêm hàng **AI**: chọn cấu hình rồi bấm **AI sửa lời đọc**. AI nhận toàn bộ đoạn chưa sửa tay trong một lần gọi, sửa lỗi chính tả/thêm dấu và mở rộng từ viết tắt theo ngữ cảnh (ví dụ `hn` là "hôm nay" hay "Hà Nội" tùy câu) — thay cho việc ngồi sửa từng đoạn và thêm từng từ vào từ điển. Từ viết tắt mới AI dùng mà từ điển riêng chưa có sẽ **tự được học vào từ điển riêng**, lần sau từ điển nội bộ xử lý được ngay cả khi không gọi AI. Lời đọc đã sửa tay, đoạn để im lặng và lựa chọn Đọc theo chữ gốc không bị AI đụng vào. AI lỗi/hết hạn mức thì app báo rõ và giữ nguyên nội dung — không chặn việc dựng video.

Bấm **Cấu hình AI** để thêm nhà cung cấp (một adapter OpenAI-compatible dùng chung):

- **Pollinations** — free, **không cần API key**, thử ngay được; giới hạn khoảng 100 lượt/ngày theo IP.
- **Groq** — free, lấy key tại console.groq.com (model `llama-3.3-70b-versatile`), nhanh và hạn mức cao.
- **Google Gemini** — free, lấy key tại aistudio.google.com (model `gemini-2.5-flash-lite`).
- **OpenRouter** — free, lấy key tại openrouter.ai, dùng model có đuôi `:free`.
- **Tùy chỉnh** — bất kỳ endpoint OpenAI-compatible nào khác (kể cả model chạy local).

API key được mã hóa DPAPI trên máy như cấu hình giọng đọc, không nằm trong job hay file xuất. Trong cửa sổ cấu hình còn có ô **Tự áp dụng AI cho job chưa duyệt**: bật lên thì hàng đợi/chế độ tự động tự chạy AI sửa lời đọc trước khi render (job đã duyệt tay thì giữ nguyên; AI lỗi thì dùng từ điển cũ và ghi log, video vẫn dựng bình thường).

## Bản 2.3 — Thêm / cập nhật từ viết tắt ngay khi duyệt

Ngay dưới thanh công cụ trong **Duyệt comment & sửa lời đọc**, nhập **Từ viết tắt** và **Nghĩa / cách đọc**, rồi bấm **Lưu / cập nhật từ** hoặc Enter. Ví dụ `đt` → `điện thoại`. Dữ liệu được lưu ngay trong từ điển riêng, dùng chung cho các bài mới và được nhớ sau khi đóng / mở ứng dụng. Nhập lại cùng từ để cập nhật nghĩa; không phân biệt chữ hoa / thường và chỉ thay đúng từ, không thay một phần trong từ dài hơn.

Khi lưu, các lời đọc tự động đang hiển thị được cập nhật ngay và ghi vào bản nháp; dòng gợi ý cũng đổi theo nghĩa mới. Lời đọc đã sửa tay, lựa chọn Đọc theo chữ gốc và cảnh im lặng được giữ nguyên. Muốn áp dụng từ điển mới cho một câu đã sửa tay, bấm **Gợi ý lại lời đọc** ở câu đó. Nút **Từ điển riêng** vẫn cho phép sửa nhiều từ cùng lúc và áp dụng theo cùng cách.

Nút **LƯU & DÙNG NỘI DUNG** vẫn chốt nội dung của video; cập nhật từ điển không sửa các video MP4 đã xuất. Bản mới nằm ở `dist/ThreadsStudioPro23`; hai tệp `MO_PRO.cmd` / `MO_TOOL.cmd` ưu tiên bản này khi đã kiểm tra xong. Nếu đang mở bản cũ, lưu nội dung đang sửa, đóng app rồi mở lại bằng CMD để dùng bản 2.3 với cùng dữ liệu.

## Bản 2.2 — Duyệt lời đọc và chèn theo từng comment

Mở **MO_PRO.cmd** hoặc **MO_TOOL.cmd** ngay trong thư mục dự án. Hai nút mở ưu tiên bản 2.2 khi có `dist/ThreadsStudioPro22/READY`. Dữ liệu dùng chung tại `data/` của thư mục chứa nút mở; giữ nguyên thư mục này để tiếp tục dùng hàng đợi, giọng API và thư viện cũ. Nếu chạy EXE trực tiếp, ứng dụng dùng dữ liệu cạnh EXE; nên mở qua hai tệp CMD để dùng đúng dữ liệu hiện tại.

### Duyệt bộ lọc và sửa phát âm

1. Trong **Tạo hàng loạt**, dán link rồi chọn **Xem & chọn bình luận**. Mỗi bài/comment có một khung riêng, gồm nội dung hiển thị và **Lời đọc chính xác**. Bộ lọc chỉ gợi ý chọn câu; comment nghi quảng cáo vẫn xuất hiện để bạn chọn giữ.
2. Sửa trực tiếp lời đọc, ví dụ `bn ở hn có bt...` → `bạn ở Hà Nội có biết...`. Các gợi ý có **(?)** là từ có nhiều nghĩa, cần tự kiểm tra. Bộ từ điển là quy tắc, không phải mô hình hiểu ngữ cảnh và không bảo đảm đoán đúng mọi viết tắt.
3. **Gợi ý lại lời đọc** tạo lại từ nội dung hiện tại; **Đọc theo chữ gốc** giữ nguyên chữ. Sửa nội dung bên trái không tự ghi đè lời đọc đã duyệt bên phải. Để trống lời đọc khi muốn cảnh im lặng. Cài đặt bíp che từ tục vẫn áp dụng khi được bật.
4. **Từ điển riêng** cho phép nhập mỗi dòng `viết tắt = cách đọc`, ví dụ `hn = Hà Nội`. Quy tắc riêng được ưu tiên và dùng cho các video mới chưa có lời đọc duyệt. Với câu đã duyệt, bấm Gợi ý lại để áp dụng. Một câu có thể sửa riêng mà không đổi nghĩa viết tắt ở các câu khác.
5. **Nghe thử lời đọc** dùng giọng hiện đang chọn hoặc giọng của tác vụ. Với giọng API, thao tác này có thể sử dụng hạn mức của dịch vụ như chức năng nghe thử API hiện có.
6. Có thể đổi thứ tự, thêm comment, bỏ chọn comment, lưu nháp và xuất dự án JSON. **LƯU & DÙNG NỘI DUNG** chốt cả câu đã chọn và lời đọc; sau đó thêm vào hàng đợi. Nội dung đã chốt được lưu qua lần mở app tiếp theo. Đóng cửa sổ duyệt tự lưu bản nháp; mở lại sẽ khôi phục cả câu từng bỏ chọn để bạn có thể chọn lại.
7. Tác vụ chưa chạy: chọn trong **Hàng đợi → Duyệt nội dung / lời đọc**. Video đã tạo: chọn trong **Thư viện → Sửa nội dung / lời đọc**, lưu thành tác vụ mới rồi Bắt đầu chạy. Chức năng này cần dự án gốc; video MP4 nhập ngoài hoặc bản chỉ ghép media không có dự án lời đọc thì sửa lời đọc từ bản Threads gốc.

Nội dung dài vẫn chia nhiều trang. Lời đọc đã sửa được chia theo các trang, không lặp lại toàn bộ lời đọc ở mỗi trang; bản 2.2 ghi danh tính comment vào timeline để các trang của cùng một comment nằm chung một khung media. Các timeline cũ thiếu danh tính comment sẽ hiện theo từng cảnh.

### Chèn ảnh, video và âm thanh sau khi đã xuất

1. Chọn một video trong **Thư viện**, bấm **Chèn media theo comment**. Tab **Theo comment** liệt kê bài gốc và từng comment, nội dung cùng mốc bắt đầu/kết thúc.
2. Chọn **Trong lúc đọc comment** để phủ ảnh/video hoặc phát âm thanh cùng câu đọc. Chọn **Sau comment (chèn đoạn)** để chèn ảnh/clip thành một đoạn riêng sau câu đó, rồi tiếp tục video gốc. Âm thanh riêng luôn phát cùng comment.
3. Ngay trong khung comment, bấm **+ Ảnh**, **+ Video** hoặc **+ Âm thanh**. Media được sao chép vào thư mục dữ liệu và tự lưu nháp. Mặc định dài tối đa 3 giây; lớp phát trong comment được giới hạn theo thời lượng comment.
4. Bấm **Sửa lớp** dưới comment để mở **Thông số lớp**: chỉnh thời điểm, thời lượng, vị trí, âm lượng, độ hiện, keyframe hoặc xóa lớp. Bấm **Lưu lớp media** sau khi chỉnh; khi xuất, những thay đổi trong biểu mẫu đang sửa cũng được lưu. Nút lưu nháp hoạt động sau thay đổi lớp, kéo timeline, keyframe và di chuyển lớp.
5. **LƯU & XUẤT FILE MỚI** lưu bản nháp và tự bắt đầu hàng đợi. File hoàn tất xuất hiện trong Thư viện. Video gốc giữ nguyên. Bản mới có timeline comment đã dịch đúng theo các đoạn chèn, có thể chọn và tiếp tục chèn thêm ở lần sau.

Mỗi video có bản nháp media riêng, mở lại video sẽ khôi phục các lớp đang chỉnh. Bộ media của video gốc không tự áp dụng lại lên bản đã xuất, vì các lớp đó đã được ghép vào hình/tiếng của bản mới. Có thể tiếp tục thêm lớp mới lên bản đó.

Video nhập ngoài không có timeline comment thì dùng **Thông số lớp**, Cảnh = 0. Video cũ bị mất liên kết timeline do đổi tên được tìm lại bằng mã tác vụ khi chỉ có một dự án khớp. Không thể tự tách lại comment từ một MP4 không có dữ liệu dự án.

### Theo dõi thời gian

**Hàng đợi** hiển thị thời điểm tạo, thời gian đã chạy và thời gian còn lại **ước tính (~)** khi có tiến độ dựng. **Thư viện** hiển thị thời điểm hoàn tất/nhập cùng độ dài video. Giờ hiển thị theo GMT+7. Báo cáo CSV có thêm mốc bắt đầu/kết thúc. Tác vụ cũ chưa ghi thời gian chạy hiển thị dấu gạch; bản nâng cấp không tự dựng lại lịch sử này. Ước tính có thể thay đổi khi ghép media hoặc các cảnh có thời lượng khác nhau.

### Kiểm tra bản nâng cấp

```powershell
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm ThreadsStudioPro.spec
python tests/verify_release.py dist/ThreadsStudioPro22
```

Chỉ tạo tệp `dist/ThreadsStudioPro22/READY` sau khi kiểm tra bản đóng gói thành công. Tệp này giúp nút mở không chọn một bản đóng gói chưa hoàn tất. Khi tự đóng gói, đóng bản EXE 2.2 đang chạy trước.

## Bản 2.1 — API giọng đọc và chèn media

### Kết nối thêm giọng đọc

1. Mở tab **API giọng đọc**, chọn **Cấu hình mới** và loại dịch vụ.
2. Đặt tên, endpoint, Voice/Voice ID, model và API key. Mẫu mặc định có sẵn cho **OpenAI/tương thích**, **ElevenLabs**, **Azure Speech**. Có thể tạo nhiều cấu hình cho nhiều giọng hoặc nhiều dịch vụ.
3. **Lưu cấu hình**, rồi dùng **Nghe thử cấu hình đã lưu** với đoạn ngắn. Khi nghe thử sẽ gửi nội dung đến dịch vụ và có thể dùng hạn mức/tính phí theo tài khoản API của bạn. Các bài test bàn giao sử dụng API mô phỏng và HTTP localhost; chưa gọi dịch vụ trả phí bằng key cá nhân.
4. Tại **Tạo hàng loạt**, chọn cấu hình trong menu dưới giọng Edge. Khi chọn API, các lựa chọn Edge được khóa để tránh nhầm. Cấu hình có thể lưu trong preset và sửa riêng cho từng tác vụ chờ/lỗi.

Key lưu bằng DPAPI trong dữ liệu ứng dụng, không đưa vào job, preset, timeline hoặc CSV. Có thể để trống ô key khi cập nhật để giữ key cũ. Khi đổi đích endpoint/xác thực, cần nhập lại key cho đích mới. Gỡ cấu hình không thu hồi key trên dịch vụ; các tác vụ tham chiếu cấu hình đã gỡ cần chọn giọng lại.

API trả âm thanh được kiểm tra bằng ffprobe, chuẩn hóa MP3 và lưu đệm trước khi ghép. Khi API lỗi, tool báo lỗi cho tác vụ, không tự đổi sang giọng Edge và không tự gửi lại yêu cầu có thể phát sinh phí. Tốc độ và Voice ID phải được model/dịch vụ hỗ trợ.

**HTTP JSON tùy chỉnh** dành cho dịch vụ khác:

- Endpoint đầy đủ, header API key và tiền tố key có thể cấu hình. Ví dụ `Authorization` và `Bearer ` (có dấu cách cuối), hoặc `xi-api-key` và tiền tố rỗng.
- Body là JSON object, dùng `{text}`, `{voice}`, `{model}`, `{speed}`. Thay thế là dữ liệu, không thực thi mã.
- `audio`: response chứa trực tiếp tệp âm thanh.
- `base64`: response JSON chứa chuỗi base64 tại đường dẫn đã chọn, ví dụ `data.audio`.
- `url`: response JSON chứa URL HTTPS âm thanh đã sẵn sàng, ví dụ `data.audio_url`. Tool tải URL không kèm API key. API yêu cầu polling/job bất đồng bộ riêng hoặc quy trình xác thực khác cần adapter bổ sung; cấu hình URL chưa sẵn sàng sẽ báo lỗi, không tự tạo lại giọng.
- API từ xa dùng HTTPS. HTTP chỉ được phép với localhost cho dịch vụ chạy trên máy. Không đưa key vào endpoint, body hoặc nội dung nghe thử.

Tham khảo giao thức: [OpenAI Speech](https://developers.openai.com/api/reference/resources/audio/subresources/speech/methods/create), [ElevenLabs](https://elevenlabs.io/docs/api-reference/text-to-speech/convert), [Azure Speech](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech).

### Chèn meme, ảnh hoặc clip

1. Trong **Thư viện video**, chọn một video. Mở **Chèn meme / media**, bấm **Dùng video chọn trong Thư viện**.
2. **Chọn meme / ảnh / clip**, đặt thông số rồi **Lưu lớp media**. Nút Lưu cần bấm sau mỗi lần sửa thông số.
3. **Phủ lên video**: đặt thời điểm, thời lượng, X/Y, chiều rộng, độ hiện và âm lượng clip nếu có. Vị trí dựa trên 720×1280, tự nhân tỷ lệ khi video nguồn là 1080p. PNG giữ nền trong suốt. **Phủ toàn khung** đặt X/Y=0, rộng=720 và giữ tỷ lệ nguồn; ảnh/clip không đúng 9:16 có thể chưa phủ hết chiều cao.
4. **Chèn đoạn rồi tiếp tục**: chèn ảnh/clip thành một đoạn toàn khung, video gốc tạm dừng rồi tiếp tục với nội dung/âm thanh gốc. Đoạn giữ tỷ lệ, thêm nền đen khi khác tỷ lệ. Ở chế độ này X/Y, chiều rộng và độ hiện không áp dụng; dùng thời điểm, thời lượng, offset, âm thanh và âm lượng. Video kết quả dài thêm bằng tổng thời lượng các đoạn chèn.
5. `Offset` là thời điểm bắt đầu trong clip nguồn. Clip ngắn được lặp để đủ thời lượng đã đặt. Ảnh là khung tĩnh; GIF xử lý như clip động.
6. **Cảnh = 0**: điểm chèn đoạn tính trên video gốc; thời điểm lớp phủ tính trên video sau khi chèn. **Cảnh > 0**: dùng số cảnh trong timeline do tool tạo; thời điểm là số giây tính từ đầu cảnh. Tool báo lỗi nếu vượt cảnh/video. Video ngoài hoặc bản chỉnh không có timeline thì chọn 0.
7. Nhập thời điểm xem trước và bấm **Cập nhật xem trước** để thấy bố cục ở giây đó. Xem trước ảnh tĩnh không phát âm thanh; video xuất có âm thanh theo lựa chọn.
8. **XUẤT BẢN CHỈNH SỬA** đưa việc vào Hàng đợi; bấm **Bắt đầu chạy**. Video gốc giữ nguyên, bản mới vào Thư viện để chọn đăng TikTok.

Có thể thêm nhiều lớp, xóa lớp, lưu/mở bộ media JSON. Lớp sau nằm trên lớp trước. Khi chọn tệp qua giao diện và lưu lớp, tool sao chép media vào `data/media_assets` để tránh mất liên kết nếu tệp nguồn bị di chuyển. Bộ JSON mở từ máy khác vẫn cần các đường dẫn media hợp lệ.

Muốn dùng cùng bộ media cho nhiều video mới, bật **Áp dụng bộ media này khi thêm lô video mới**, rồi thêm link/dự án vào hàng đợi. Các tác vụ giữ bản sao cài đặt riêng. Chọn thời điểm phù hợp với tất cả video trong lô; mục vượt thời lượng sẽ báo lỗi riêng.

Video ví dụ: `outputs/PRO21_meme_reaction_demo.mp4`, dùng meme/clip trích từ video mẫu 2 bạn cung cấp. Bộ mẫu: `outputs/demo_media_set.json`.

Mở **MO_PRO.cmd** hoặc **MO_TOOL.cmd** trong `C:\Tool_Thred`. Cả hai ưu tiên bản 2.1 tại `dist\ThreadsStudioPro21\ThreadsStudioPro.exe`. Bản 2.0 vẫn giữ ở thư mục cũ. Giữ EXE cùng thư mục `_internal`, `assets` và `data`; không chỉ sao chép riêng EXE. Trước khi tự đóng gói lại bằng PyInstaller, đóng ứng dụng và sao lưu thư mục `data`.

## Tạo nhiều video

1. Trong **Tạo hàng loạt**, dán nhiều link Threads, mỗi dòng một link; hoặc nhập TXT / CSV.
2. Chọn mẫu thẻ giữa, thẻ trên hoặc lưới xanh. Bật **Tạo cả 3 mẫu** nếu muốn ba video cho mỗi nguồn.
3. Chọn video nền, nhạc, giọng đọc, số bài tối đa, 720p/1080p và thư mục xuất. Số bài tính cả bài gốc. Có thể lưu cài đặt thành preset.
4. Bấm **THÊM LINK VÀO HÀNG ĐỢI**, rồi **Bắt đầu chạy**.
5. Máy mặc định dựng tối đa 2 tác vụ đồng thời; có thể chọn 1–3 ở **Cài đặt**. Tạm dừng chỉ ngừng nhận việc mới; **Hủy mục chọn** dừng tác vụ đã chọn.
6. Video thành công tự vào **Thư viện video**. Tác vụ lỗi có thông tin riêng, không làm hỏng cả lô. Có thể **Sửa tác vụ**, đổi giọng/tắt giọng, rồi **Thử lại mục lỗi** và **Bắt đầu chạy**.

Hàng đợi, lịch sử và preset được lưu trong SQLite. Sau khi đóng giữa chừng, tác vụ chưa xong chuyển sang **Gián đoạn**, không tự chạy lại. Chọn Thử lại khi muốn tiếp tục. Video đã hoàn tất được khôi phục vào thư viện mà không dựng lại.

## Chỉnh nội dung trước khi dựng

**Mở trình sửa & xem trước** mở cửa sổ chỉnh từng dự án. Lấy bài, sửa/thêm/xóa/sắp xếp bình luận, chọn mẫu và xem trước, rồi **Lưu** dự án. Quay lại Pro, dùng **Nhập dự án** để đưa một hoặc nhiều dự án đã chỉnh vào hàng đợi.

Threads chỉ cho lấy phần nội dung/bình luận công khai mà trang trả về. Đã sửa lỗi nhận nhầm link `/media` ở bài có ảnh; có phương án lấy bài gốc từ metadata công khai nếu phần giao diện chưa tải được. Khi dùng phương án dự phòng, tool nói rõ chưa có bình luận, không tự tạo bình luận hoặc số tương tác.

## Giọng đọc

Có giọng Việt Hoài My/Nam Minh, Malay, English và Emma đa ngôn ngữ. Một số thời điểm dịch vụ giọng Việt trả rỗng; tool thử lại và kiểm tra tệp âm thanh trước khi ghép. Lựa chọn **Dự phòng giọng đa ngôn ngữ** cho phép dùng Emma khi giọng Việt lỗi. Giọng thực dùng được ghi trong `timeline.json` cạnh video. Có thể tắt lựa chọn này nếu chỉ muốn đúng giọng đã chọn. Công cụ không tự dịch nội dung.

## Thư viện và chọn video đăng

- Video do Pro dựng xong tự xuất hiện trong thư viện; **Nhập MP4 có sẵn** cũng nhận các video có sẵn trên máy.
- Chọn một mục để xem ảnh, caption và đường dẫn; **Xem video** mở bằng trình phát của Windows.
- **Sửa caption** chỉnh caption và hashtag riêng cho từng video.
- Ctrl / Shift để chọn nhiều mục, rồi **Chọn để đăng TikTok**. Việc dựng xong không tự gửi hoặc đăng.

## TikTok Studio qua trình duyệt

Không cần tài khoản nhà phát triển TikTok cho cách này.

1. Tại tab TikTok, đặt tên hồ sơ (ví dụ `main`, `kenh_2`), bấm **Mở / đăng nhập**.
2. Đăng nhập hoặc quét QR trực tiếp trong cửa sổ Microsoft Edge. Tool dùng thư mục hồ sơ riêng, không đọc hồ sơ Edge/Chrome mặc định. Nếu có CAPTCHA, hoàn tất thủ công trên trang TikTok.
3. Chọn **một video** trong Thư viện, kiểm tra caption, bấm **Tải video đã chọn** và xác nhận.
4. Tool chọn tệp và điền caption vào TikTok Studio. Chờ tải xong, kiểm tra đúng tài khoản, quyền xem và các lựa chọn trên TikTok, rồi **bấm Đăng tại TikTok**.
5. Mỗi lượt dùng tab riêng. Tool không tự bấm Đăng và không coi “đã chọn tệp” là “đã đăng”. Sau khi nhìn thấy bài trên TikTok, có thể chọn lịch sử và bấm **Xác nhận đã đăng trên web** để ghi nhận thủ công.

TikTok thay đổi giao diện có thể khiến thao tác chọn tệp/điền caption cần làm thủ công; tool giữ tab và báo đường dẫn video. Đây là hỗ trợ trình duyệt, không phải API đã được TikTok bảo đảm. Chưa kiểm thử đăng thật khi chưa có phiên tài khoản của bạn.

## TikTok API — nhiều video đã chọn

Đây là lựa chọn bổ sung cho tài khoản có access token TikTok hợp lệ, đã được cấp quyền Content Posting API.

1. Trong Cài đặt nhập tên gợi nhớ và token được TikTok cấp. **Không gửi token vào cuộc trò chuyện.** Token lưu bằng Windows DPAPI của người dùng hiện tại, không ghi vào log hoặc CSV.
2. Chọn tài khoản và hình thức gửi ở tab TikTok:
   - **Gửi vào hộp thư TikTok** cần `video.upload`. TikTok gửi thông báo trong hộp thư; bạn mở TikTok để hoàn tất, chưa phải đã đăng. Caption lưu trong tool để tham khảo khi hoàn tất; API hộp thư không nhận caption.
   - **Đăng trực tiếp** cần `video.publish`. Bấm **Kiểm tra tài khoản**, xem đúng tên tài khoản, chọn quyền xem TikTok trả về. Không có quyền xem mặc định. Có lựa chọn nhãn AI và quyền bình luận; duet/stitch được tắt trong tích hợp hiện tại.
3. Chọn các video trong Thư viện. Trước khi gửi, tool hiển thị danh sách, tài khoản, hình thức và caption để xác nhận. Mỗi mục giữ một caption riêng.
4. Xem lịch sử và bấm **Tra cứu mục API đã chọn**. Chỉ `PUBLISH_COMPLETE` là API xác nhận đăng xong; `SEND_TO_USER_INBOX` là đã gửi vào hộp thư.

Ứng dụng API chưa qua audit bị TikTok hạn chế quyền đăng, bao gồm chế độ riêng tư. Giới hạn thời lượng/quyền xem lấy từ thông tin creator cho Direct Post; tool kiểm tra kích thước và gửi các phần video tuần tự. Token hết hạn cần cập nhật lại; chưa tích hợp màn hình OAuth tự xin/refresh token.

Tool lưu publish_id ngay sau khởi tạo, trước khi gửi dữ liệu. Nếu mất mạng hoặc đóng app giữa chừng, trạng thái **Cần kiểm tra** chặn tự gửi lại để tránh trùng bài. Kiểm tra TikTok hoặc tra cứu publish_id; chỉ dùng **Cho phép gửi lại sau kiểm tra** khi đã chắc chắn chưa đăng/chưa chờ xử lý. Chưa có chế độ hẹn giờ đăng hoặc tự chạy khi Windows đã tắt.

Tài liệu chính thức: [Direct Post](https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post), [Upload vào hộp thư](https://developers.tiktok.com/docs/en/content-posting-api-reference-upload-video), [Trạng thái](https://developers.tiktok.com/docs/en/content-posting-api-reference-get-video-status).

## Tự động: Google Doc → Video → TikTok

Tab **Tự động** chạy cả dây chuyền mà không cần bấm tay từng bước:

1. Chuẩn bị một Google Doc **chỉ chứa link Threads, mỗi link một dòng** (không ghi nội dung khác). Mở Doc, bấm **Chia sẻ** và chọn **"Bất kỳ ai có đường liên kết — Người xem"** — app đọc Doc qua bản xuất văn bản công khai, không cần đăng nhập Google trên máy.
2. Dán link Doc vào tab Tự động. Đặt hai mốc: **Quét Doc mỗi X phút** (mặc định 15) và **Gửi TikTok mỗi X phút** (mặc định 60 — tức 1 video/giờ). Chọn tài khoản TikTok API và hình thức gửi (hộp thư hoặc đăng trực tiếp; quyền xem chỉ dùng khi đăng trực tiếp, mặc định SELF_ONLY).
3. Chỉnh sẵn mẫu ở tab **Tạo hàng loạt** (kiểu thẻ, giọng đọc — gồm giọng API như ElevenLabs, nhạc nền, độ phân giải) rồi bấm **Bắt đầu tự động**. Mẫu được chụp lại tại thời điểm bấm; đổi mẫu giữa chừng không ảnh hưởng lô đang chạy — muốn đổi thì Dừng rồi Bắt đầu lại.
4. Từ đó: link mới xuất hiện trong Doc sẽ tự vào hàng đợi và tự dựng; video dựng xong nằm chờ và được gửi TikTok từng cái một theo chu kỳ. Link đã quét không bao giờ bị thêm lại, video đã gửi không bao giờ bị gửi trùng (kiểm tra cả trong lịch sử gửi). Đóng rồi mở lại app, chế độ tự động tự chạy tiếp nếu lần trước đang bật.
5. Bấm **Dừng tự động** để ngừng quét và ngừng gửi; các video đã dựng vẫn ở trong Thư viện. Nút **Quét Doc ngay** để quét tức thì thay vì chờ mốc.

Lưu ý: gửi TikTok tự động đi qua Content Posting API nên cần token đã lưu ở tab Cài đặt. Chưa có tài khoản API thì app vẫn dựng video để sẵn trong Thư viện và báo lỗi ở phần gửi.

## Dữ liệu và sao lưu

- `data/studio.db`: hàng đợi, thư viện, preset, lịch sử và token được bảo vệ bằng Windows.
- `data/browser_profiles/`: phiên đăng nhập TikTok riêng. Đây là dữ liệu tài khoản; giữ trên máy của bạn.
- `outputs/`: video và thư mục `_project` chứa nội dung, thẻ PNG, âm thanh và timeline.
- `assets/`: nền gameplay và bộ nhớ đệm giọng đọc. Nền có sẵn là vùng cắt sạch từ video mẫu 2 nên góc nhìn hẹp; chọn footage sạch để đẹp hơn.
- **Xuất báo cáo CSV** xuất tình trạng sản xuất, không xuất token.
- Không xóa/di chuyển MP4 bên ngoài tool nếu vẫn muốn mở đúng đường dẫn trong thư viện. Muốn mang sang máy khác, nhập lại MP4/dự án và đăng nhập lại TikTok; DPAPI không giải mã được trên tài khoản Windows khác.

## Kiểm thử và chạy mã nguồn

Đã kiểm tra bài trong ảnh `@nguyenhoang9292/post/DgJ0tcYj8Rp`, lấy bài gốc + 30 bình luận; tạo video có giọng đọc tại `outputs/PRO_fixed_nguyenhoang_VN.mp4`. Kiểm thử lô ba mẫu nằm ở `outputs/pro_batch/` và báo cáo đo hai tác vụ dựng đồng thời tại `inspection/batch_verification/report.json`.

```powershell
python -m pip install -r requirements.txt
python pro.py
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm ThreadsStudioPro.spec
```

Windows cần Microsoft Edge, FFmpeg và ffprobe. Mã nguồn tách thành các phần: `store.py` (dữ liệu), `production.py` (hàng đợi), `source.py` (Threads), `render.py` (dựng), `browser_publish.py` (TikTok Studio), `tiktok.py` (API), `secrets.py` (DPAPI), `pro.py` (giao diện).
