# GitHub issue 259 の AC 3: Ubuntu 24.04 に python3・git・ps・lsof を入れる。
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3 git procps lsof ca-certificates \
    && git config --system --add safe.directory '*'
