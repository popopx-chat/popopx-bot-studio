# POPOPX Bot Studio — 生产镜像（P1-01：非 Root 运行）
#
# 硬约束：
#   * 镜像里不含任何 popopx-cli 二进制（零二进制捆绑），CLI 需要时由宿主机
#     按 SHA-256 校验安装后只读挂载；容器内默认离线降级运行。
#   * 容器默认用户是专用非 Root 用户 popopx（UID/GID 默认 10001），
#     compose 的 cap_drop: ALL / no-new-privileges 仍在其上生效。
#   * 数据目录 /var/lib/popopx-studio 在镜像内先建好并把属主交给 popopx：
#     Docker 初始化「空」命名卷时会连同镜像里的属主一起拷贝，
#     因此首次 docker compose up 就能以非 Root 写 SQLite/WAL 与备份。
#     旧版本（root 运行）留下的命名卷需一次性 chown，见 docker-compose.yml。
#
# 构建参数（compose 会传同名变量）：
#   docker build --build-arg POPOPX_UID=1000 --build-arg POPOPX_GID=1000 -t popopx-bot-studio:local .

FROM python:3.11-slim

ARG POPOPX_UID=10001
ARG POPOPX_GID=10001

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STUDIO_HOST=0.0.0.0 \
    STUDIO_PORT=8090 \
    STUDIO_DATA_DIR=/var/lib/popopx-studio

RUN groupadd --system --gid "${POPOPX_GID}" popopx \
 && useradd --system --uid "${POPOPX_UID}" --gid popopx \
        --home-dir /nonexistent --shell /usr/sbin/nologin popopx

WORKDIR /srv/popopx-bot-studio

# 依赖层先行缓存；requirements.txt 未变时重启/重建不重复安装。
COPY studio/requirements.txt /srv/popopx-bot-studio/studio/requirements.txt
RUN pip install --no-cache-dir --disable-pip-version-check \
        -r /srv/popopx-bot-studio/studio/requirements.txt

COPY studio /srv/popopx-bot-studio/studio

# 只给必要的目录属主：数据目录（SQLite/WAL/备份/每 Bot 工作区）与源码树
# （应用运行期不写源码，但 popopx 需要可读；不开放任何 777）。
RUN mkdir -p /var/lib/popopx-studio \
 && chown -R popopx:popopx /var/lib/popopx-studio /srv/popopx-bot-studio \
 && chmod 0750 /var/lib/popopx-studio

USER popopx
WORKDIR /srv/popopx-bot-studio/studio

EXPOSE 8090

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request,sys;sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8090/healthz',timeout=5).status==200 else 1)"

CMD ["python", "-m", "app.main", "--serve"]
