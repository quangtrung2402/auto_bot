import os
import io
import requests
import logging
import matplotlib.pyplot as plt
from datetime import datetime, timezone, timedelta

# --- CẤU HÌNH LOGGING (MÚI GIỜ VIỆT NAM UTC+7) ---
VN_TZ = timezone(timedelta(hours=7))

class VNFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        dt = datetime.fromtimestamp(record.created, tz=VN_TZ)
        return dt.strftime(datefmt or "%Y-%m-%d %H:%M:%S")

handler = logging.StreamHandler()
handler.setFormatter(VNFormatter("[%(asctime)s] [%(levelname)s] %(message)s"))

is_github_actions = os.environ.get("GITHUB_ACTIONS") == "true"
log_level = logging.ERROR if is_github_actions else logging.DEBUG

logger = logging.getLogger("stock_bot")
logger.setLevel(log_level)
logger.addHandler(handler)

# --- CẤU HÌNH DANH SÁCH MÃ CỔ PHIẾU ---
def get_tickers_from_env(env_name, default_list):
    """Đọc danh sách mã cổ phiếu từ biến môi trường, phân tách bằng dấu phẩy."""
    env_val = os.environ.get(env_name)
    if not env_val:
        return default_list
    # Tách chuỗi theo dấu phẩy và xóa khoảng trắng thừa ở 2 đầu mỗi mã
    return [ticker.strip().upper() for ticker in env_val.split(",") if ticker.strip()]

# Đọc danh sách mã từ biến môi trường (Nếu không có sẽ dùng danh sách mặc định là empty)
TICKERS_HOLD = get_tickers_from_env("TICKERS_HOLD", [])     # TICKERS_HOLD = "VIC"
TICKERS_REFER = get_tickers_from_env("TICKERS_REFER", [])   # TICKERS_REFER = "FPT"

# --- LẤY DỮ LIỆU THỊ TRƯỜNG ---
def fetch_vci_ohlc(ticker, to_ts, count_back=2):
    """Gọi API công khai của VCI để lấy dữ liệu nến OHLC lịch sử cho 1 mã cổ phiếu."""
    url = "https://trading.vietcap.com.vn/api/chart/OHLCChart/gap-chart"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Origin": "https://trading.vietcap.com.vn",
        "Referer": "https://trading.vietcap.com.vn/",
    }
    payload = {
        "timeFrame": "ONE_DAY",
        "symbols": [ticker],
        "to": to_ts,
        "countBack": count_back,
    }

    res = requests.post(url, json=payload, headers=headers, timeout=10)
    res.raise_for_status()
    res_json = res.json()
    if res_json and isinstance(res_json, list):
        return res_json[0]
    return None

def get_stock_prices():
    """Tổng hợp và định dạng dữ liệu giá của toàn bộ danh sách cổ phiếu."""
    data = []
    # Gộp cả 2 danh sách, đánh dấu loại (HOLD / REFER)
    all_tickers = [(t, "HOLD") for t in TICKERS_HOLD] + [(t, "REFER") for t in TICKERS_REFER]

    to_ts = int(datetime.now(VN_TZ).timestamp())
    logger.info(f"Bắt đầu lấy dữ liệu cho {len(all_tickers)} mã cổ phiếu...")

    for ticker, group_type in all_tickers:
        try:
            # Lấy 2 phiên giao dịch gần nhất để tính biến động so với phiên liền trước
            stock_obj = fetch_vci_ohlc(ticker, to_ts, count_back=2)

            if stock_obj and len(stock_obj.get("c", [])) >= 2:
                # Lấy giá mở, cao, thấp, đóng (đơn vị: đồng)
                open_p = stock_obj["o"][-1]
                high_p = stock_obj["h"][-1]
                low_p = stock_obj["l"][-1]
                close_p = stock_obj["c"][-1]

                # Tính % tăng/giảm so với phiên trước
                prev_close = stock_obj["c"][-2]
                change = round(((close_p - prev_close) / prev_close) * 100, 2)
                sign = "+" if change > 0 else ""

                data.append({
                    "type": group_type,
                    "row_data": [
                        ticker,
                        f"{open_p:,.0f}đ",
                        f"{high_p:,.0f}đ",
                        f"{low_p:,.0f}đ",
                        f"{close_p:,.0f}đ",
                        f"{sign}{change}%"
                    ]
                })
            else:
                logger.warning(f"Không đủ dữ liệu lịch sử cho mã {ticker}.")
                data.append({"type": group_type, "row_data": [ticker, "N/A", "N/A", "N/A", "N/A", "N/A"]})
        except Exception as e:
            logger.error(f"Lỗi khi lấy dữ liệu mã {ticker}: {e}")
            data.append({"type": group_type, "row_data": [ticker, "N/A", "N/A", "N/A", "N/A", "N/A"]})

    return data

# --- VẼ BẢNG DỮ LIỆU THÀNH ẢNH ---
def generate_table_image(data, save_path=None):
    """Vẽ bảng giá cổ phiếu thành hình ảnh PNG bằng Matplotlib."""
    headers = ["Mã", "Mở", "Cao", "Thấp", "Đóng", "+/-"]
    rows = [item["row_data"] for item in data]

    # Tạo Figure và Axis
    fig, ax = plt.subplots(figsize=(7, len(rows) * 0.45 + 0.2), dpi=200)
    ax.axis('off')

    # Lấy thời gian hiển thị trên tiêu đề
    time_str = datetime.now(VN_TZ).strftime("%H:%M - %d/%m/%Y")
    title_text = f"CẬP NHẬT GIÁ CỔ PHIẾU [{time_str}]"

    # Vẽ bảng
    table = ax.table(
        cellText=rows,
        colLabels=headers,
        cellLoc='center',
        loc='center'
    )

    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1.2, 1.8)

    # Đặt tiêu đề dính sát đỉnh của bảng bằng ax.text
    # x=0.5 (căn giữa), y=1.02 (nằm sát mép trên ô Header), va='bottom' (đáy của chữ chạm sát viền ô)
    ax.text(
        0.5, 1.02, title_text,
        transform=ax.transAxes,
        fontsize=11,
        weight='bold',
        ha='center',
        va='bottom'
    )

    # Tô màu tiêu đề bảng
    for col_idx in range(len(headers)):
        cell = table[0, col_idx]
        cell.set_facecolor('#2C3E50')  # Xanh xám đậm
        cell.get_text().set_color('white')
        cell.get_text().set_weight('bold')

    # Tô màu các dòng dữ liệu (Dòng REFER có nền xanh lá nhạt và in đậm)
    for row_idx, item in enumerate(data, start=1):
        # Mặc định dòng bình thường (HOLD): Trắng / Xám nhạt kẻ ô
        is_refer = item["type"] == "REFER"
        bg_color = '#E8F5E9' if is_refer else ('#FFFFFF' if row_idx % 2 != 0 else '#F8F9FA')

        for col_idx in range(len(headers)):
            cell = table[row_idx, col_idx]
            cell.set_facecolor(bg_color)
            if is_refer:
                cell.get_text().set_weight('bold')  # In đậm mã REFER cho nổi bật

    # Lưu ảnh vào RAM
    buf = io.BytesIO()
    # Lưu ảnh sát lề tối đa (pad_inches=0.05)
    plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0.05)

    # Lưu ảnh ra ổ đĩa nếu chạy ở môi trường local/Docker
    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "wb") as f:
            f.write(buf.getbuffer())
        logger.info(f"Đã lưu ảnh kiểm tra local tại: {save_path}")

    buf.seek(0)
    plt.close(fig)

    return buf

# --- GỬI THÔNG BÁO QUA TELEGRAM ---
def send_telegram_photo():
    """Điều phối lấy dữ liệu, tạo ảnh bảng giá và gửi qua Telegram."""
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        logger.error("Thiếu biến môi trường TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID.")
        return

    # Lấy dữ liệu chứng khoán
    stock_data = get_stock_prices()

    # KIỂM TRA: Nếu không có dữ liệu/ticker nào trong danh sách -> Gửi tin nhắn cảnh báo
    if not stock_data:
        logger.warning("Danh sách mã theo dõi đang trống. Gửi tin nhắn cảnh báo tới Telegram...")
        error_message = (
            "⚠️ <b>THÔNG BÁO</b>: Hiện tại không có mã cổ phiếu nào "
            "trong danh sách theo dõi (TICKERS_HOLD / TICKERS_REFER)!"
        )
        url_text = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload_text = {
            "chat_id": chat_id,
            "text": error_message,
            "parse_mode": "HTML"
        }
        res = requests.post(url_text, json=payload_text, timeout=10)
        if res.status_code != 200:
            logger.error(f"Gửi tin nhắn cảnh báo thất bại: {res.text}")
        else:
            logger.info("Đã gửi tin nhắn cảnh báo thành công.")
        return

    # Nếu CÓ DATA -> Tiến hành gen ảnh và gửi qua sendPhoto
    # Chỉ lưu file ảnh khi không chạy trên GitHub Actions
    save_path = None if is_github_actions else "output/result.png"
    img_buf = generate_table_image(stock_data, save_path=save_path)

    # Gửi ảnh sang Telegram bằng sendPhoto API
    url_photo = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
    payload_photo = {"chat_id": chat_id}
    files = {"photo": ("stock_table.png", img_buf, "image/png")}

    res = requests.post(url_photo, data=payload_photo, files=files, timeout=15)
    if res.status_code != 200:
        logger.error(f"Gửi ảnh qua Telegram thất bại: {res.text}")
    else:
        logger.info("Đã gửi ảnh bảng giá cổ phiếu lên Telegram thành công!")

if __name__ == "__main__":
    send_telegram_photo()
