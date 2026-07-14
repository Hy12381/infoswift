# Info-Swift Dockerfile
# 基于 Python 3.11.7 的生产环境镜像

FROM python:3.11.7-slim

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    # MySQL客户端
    default-libmysqlclient-dev \
    build-essential \
    pkg-config \
    # 网络工具
    curl \
    wget \
    # Git（用于某些Python包）
    git \
    # 清理
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# 复制项目文件
COPY . .

# 创建必要的目录
RUN mkdir -p logs var models staticfiles media

# 复制启动脚本
COPY docker-entrypoint.sh /docker-entrypoint.sh
RUN chmod +x /docker-entrypoint.sh

# 暴露端口
EXPOSE 8000

# 设置启动脚本
ENTRYPOINT ["/docker-entrypoint.sh"]

# 默认命令
CMD ["web"]
