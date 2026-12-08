FROM python:3.11-slim

ENV TZ=Asia/Ho_Chi_Minh
ENV PYTHONUNBUFFERED=1
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

# Cài đặt font hệ thống để Matplotlib vẽ ảnh không bị lỗi ô vuông
RUN apt-get update && apt-get install -y --no-install-recommends \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy file requirements.txt vào trước và cài đặt thư viện
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ source code vào
COPY . .

CMD ["python", "auto_stock.py"]