# POPOPX Bot Studio — 生产镜像（P3-01：多阶段构建 + 固定补丁版本）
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
#   * 构建阶段只装 studio/requirements.txt（运行期依赖，全部精确版本），
#     源码、前端 node_modules、测试与文档都不进最终镜像。
#
# 基础镜像同时固定补丁版本与 digest（manifest list，含 linux/amd64 与 linux/arm64）。
# digest 来源：Docker Hub registry 的 Docker-Content-Digest（2026-12-08 读取），
# 两处 FROM 必须同步更新。升级步骤：
#   docker pull python:3.11.18-slim-bookworm
#   docker inspect --format '{{index .RepoDigests 0}}' python:3.11.18-slim-bookworm
#   # 把两处 FROM 的 sha256 一起替换；不要在离线环境猜哈希。
#
# 构建参数（compose 会传同名变量）：
#   docker build --build-arg POPOPX_UID=1000 --build-arg POPOPX_GID=1000 -t popopx-bot-studio:local .

# ---------------------------------------------------------------- builder
FROM python:3.11.18-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1 AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# 依赖层先行缓存：requirements 未变时，仅源码改动不会重装依赖。
COPY studio/requirements.txt /build/studio/requirements.txt
RUN pip install --prefix=/install --no-cache-dir --disable-pip-version-check \
        -r /build/studio/requirements.txt

# ---------------------------------------------------------------- runtime
FROM python:3.11.18-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1 AS runtime

ARG POPOPX_UID=10001
ARG POPOPX_GID=10001

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STUDIO_HOST=0.0.0.0 \
    STUDIO_PORT=8090 \
    STUDIO_DATA_DIR=/var/lib/popopx-studio

# 只从构建阶段拷贝已安装的运行期依赖，不携带构建缓存与安装器残留。
COPY --from=builder /install /usr/local

# Debian 基础镜像在 tag 发布后仍会收到 bookworm-security 修复；构建时应用可修复的
# 补丁（vendor 标记 will_not_fix/fix_deferred/affected 的 CVE 由 Trivy 的
# ignore-unfixed 排除，不进阻塞门禁；含未修复项的完整清单见 CI 上传的
# trivy-full-report 工件）。
RUN apt-get update \
 && apt-get -y upgrade \
 && rm -rf /var/lib/apt/lists/*

# 运行期不需要 pip/setuptools/wheel：删除可去掉其 vendored 组件的已知漏洞
# （Trivy 会逐 METADATA 扫描 setuptools/_vendor 下的副本）。
RUN python -m pip uninstall -y pip setuptools wheel

RUN groupadd --system --gid "${POPOPX_GID}" popopx \
 && useradd --system --uid "${POPOPX_UID}" --gid popopx \
        --home-dir /nonexistent --shell /usr/sbin/nologin popopx

WORKDIR /srv/popopx-bot-studio

COPY studio /srv/popopx-bot-studio/studio

# 只给必要的目录属主：数据目录（SQLite/WAL/备份/每 Bot 工作区）与源码树
# （应用运行期不写源码，但 popopx 需要可读；不开放任何 777）。
RUN mkdir -p /var/lib/popopx-studio \
 && chown -R popopx:popopx /var/lib/popopx-studio /srv/popopx-bot-studio \
 && chmod 0750 /var/lib/popopx-studio

USER popopx
WORKDIR /srv/popopx-bot-studio/studio

EXPOSE 8090

# 存活探针沿用 /healthz（兼容旧部署）；编排系统如需「关键依赖不可用即摘流」，
# 对 /ready 做就绪检查：数据库或 schema 版本异常时它返回 503。
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request,sys;sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8090/healthz',timeout=5).status==200 else 1)"

CMD ["python", "-m", "app.main", "--serve"]
