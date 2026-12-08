# Auto Bot

Bot Python theo dõi giá cổ phiếu Việt Nam, lấy dữ liệu OHLC hai phiên gần nhất từ API công khai của VCI, tạo bảng giá bằng Matplotlib và gửi ảnh qua Telegram Bot.

## Tính năng

- Theo dõi các mã nắm giữ và mã tham khảo qua biến môi trường.
- Hiển thị giá mở, cao, thấp, đóng và phần trăm thay đổi so với phiên trước.
- Tô màu nền xanh lá và in đậm các mã trong danh sách tham khảo.
- Ghi log theo múi giờ Việt Nam (UTC+7).
- Hỗ trợ chạy bằng Docker hoặc GitHub Actions.
- Tự lưu ảnh `output/result.png` khi chạy Docker.

## Cấu trúc chính

- `auto_stock.py`: lấy dữ liệu, tạo ảnh bảng giá và gửi Telegram.
- `.env.example`: mẫu biến môi trường.
- `Dockerfile`: môi trường chạy Python trong Docker.
- `run.sh`: build không được tích hợp trong script này, vì vậy script chỉ chạy image `stock-bot` và lưu log ra `output/bot.log`.
- `.github/workflows/stock_bot.yaml`: workflow GitHub Actions.

## Yêu cầu

- Docker và Docker Compose không bắt buộc.
- Telegram Bot Token và Chat ID.

## Cấu hình Docker

Tạo file `.env` từ mẫu:

```bash
cp .env.example .env
```

Nội dung:

```dotenv
TELEGRAM_BOT_TOKEN=bot_token_tu_botfather
TELEGRAM_CHAT_ID=chat_id_nhan_thong_bao
TICKERS_HOLD=VIC,HPG,TCB
TICKERS_REFER=MWG,HDG,TPB
```

- `TICKERS_HOLD`: danh sách mã nắm giữ.
- `TICKERS_REFER`: danh sách mã tham khảo.
- Các mã được phân tách bằng dấu phẩy; khoảng trắng thừa và chữ thường đều được xử lý.
- Nếu không có danh sách mã, bot sẽ gửi thông báo cảnh báo thay vì tạo bảng.
- Không commit file `.env`.

## Chạy bằng Docker

Build image:

```bash
docker build -t stock-bot .
```

Chạy container bằng script:

```bash
chmod +x run.sh
./run.sh
```

Hoặc chạy trực tiếp:

```bash
docker run --rm \
  --env-file .env \
  -e PYTHONUNBUFFERED=1 \
  -v "$(pwd):/app" \
  stock-bot
```

Kết quả mong đợi:

- Bot tạo và lưu ảnh tại `output/result.png`.
- Bot gửi ảnh tới Telegram Chat ID đã cấu hình.
- Log thành công xuất hiện trên terminal.
- Log khi dùng `run.sh` được lưu tại `output/bot.log`.
- Nếu thiếu dữ liệu hoặc Telegram credentials, log sẽ ghi lỗi chi tiết.

## Chạy bằng GitHub Actions

### Cấu hình repository

1. Mở repository trên GitHub.
2. Vào **Settings > Secrets and variables > Actions > Repository secrets**.
3. Tạo các secret sau:

| Secret | Nội dung |
| --- | --- |
| `TELEGRAM_BOT_TOKEN` | Token của Telegram Bot |
| `TELEGRAM_CHAT_ID` | Chat ID nhận ảnh |
| `TICKERS_HOLD` | Ví dụ: `VIC,HPG,TCB` |
| `TICKERS_REFER` | Ví dụ: `MWG,HDG,TPB` |

### Các cách kích hoạt workflow

Workflow `.github/workflows/stock_bot.yaml` có thể chạy khi:

- Push code mới lên nhánh `master`.
- Chạy thủ công tại **Actions > Daily Stock Price Bot > Run workflow**.
- Nhận `repository_dispatch` event với type `trigger-stock-bot` từ dịch vụ cron bên ngoài.

### Tạo GitHub Personal Access Token (PAT)

Để gọi API `repository_dispatch`, hãy tạo fine-grained PAT:

1. Trên GitHub, mở **Settings > Developer settings > Personal access tokens > Fine-grained tokens**.
2. Chọn **Generate new token**.
3. Chọn tài khoản sở hữu repository tại **Resource owner**.
4. Chọn **Only select repositories**, sau đó chọn repository cần kích hoạt workflow.
5. Trong **Repository permissions**, đặt **Contents** thành **Read and write**.
6. Chọn thời hạn token, tạo token và sao chép lại. GitHub chỉ hiển thị giá trị token đầy đủ một lần.
7. Lưu token trong secret manager của dịch vụ cron với tên `GITHUB_PAT`. Không ghi token trực tiếp vào source code, commit hoặc log.

Ví dụ kích hoạt qua GitHub REST API:

```bash
curl -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer ${GITHUB_PAT}" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  https://api.github.com/repos/<OWNER>/<REPOSITORY>/dispatches \
  -d '{"event_type":"trigger-stock-bot"}'
```

Thay `<OWNER>` và `<REPOSITORY>` bằng chủ sở hữu và tên repository. Khi chạy lệnh thủ công, hãy đặt `GITHUB_PAT` trong môi trường; với cron bên ngoài, cấu hình nó bằng secret của dịch vụ đó.

## Ghi chú

- GitHub Actions không lưu `output/result.png` vì script bỏ lưu file khi phát hiện biến `GITHUB_ACTIONS=true`.
- Chỉ nên commit file `.env.example`, không commit file `.env` chứa token.
- Khi API VCI không phản hồi hoặc mã không đủ hai phiên, bot ghi N/A cho mã đó.
