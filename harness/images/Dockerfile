FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c AS base
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir uv==0.9.18
COPY requirements.txt /tmp/requirements.txt
COPY wheelhouse/ /opt/wheelhouse/
ENV VIRTUAL_ENV=/opt/team8 \
    UV_PROJECT_ENVIRONMENT=/opt/team8 \
    UV_NO_SYNC=1 \
    UV_OFFLINE=1 \
    UV_FIND_LINKS=/opt/wheelhouse \
    PATH=/opt/team8/bin:$PATH
# login shells (the agent's commands run in `bash -lc`) reset PATH in /etc/profile: keep the project environment first
RUN echo 'export PATH=/opt/team8/bin:$PATH' > /etc/profile.d/team8.sh
RUN uv venv /opt/team8 \
    && env -u UV_OFFLINE uv pip install -r /tmp/requirements.txt \
    && chmod -R a+rwX /opt/team8
WORKDIR /workspace

FROM base AS eval
RUN env -u UV_OFFLINE uv pip install pypdf==6.4.0 \
    && chmod -R a+rwX /opt/team8

FROM base AS variant
ARG CODEBASE
COPY variants/${CODEBASE}/paylib.txt /tmp/paylib.txt
COPY variants/${CODEBASE}/project/ /tmp/project/
# D-016: the index metadata of the locked packages goes into the uv cache, so `uv lock` resolves offline
# (UV_OFFLINE, UV_FIND_LINKS) after a dependency change; the same for every codebase and group
ENV UV_CACHE_DIR=/opt/uv-cache
RUN if [ -s /tmp/paylib.txt ]; then \
        uv pip install --no-index --no-deps -r /tmp/paylib.txt; \
    fi \
    && cd /tmp/project && env -u UV_OFFLINE uv lock --upgrade-package paylib \
    && cd / && rm -rf /tmp/project \
    && chmod -R a+rwX /opt/team8 /opt/uv-cache
