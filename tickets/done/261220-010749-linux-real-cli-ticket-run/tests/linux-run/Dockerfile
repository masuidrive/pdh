FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
      python3 git curl ca-certificates tmux procps less nodejs npm ripgrep \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g @openai/codex@latest
RUN useradd -m -s /bin/bash dev
USER dev
WORKDIR /home/dev
RUN curl -fsSL https://claude.ai/install.sh | bash
ENV PATH=/home/dev/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
RUN git config --global user.name "pdh103 dev" && git config --global user.email "dev@example.invalid" && git config --global init.defaultBranch main
CMD ["sleep", "infinity"]
