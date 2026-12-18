# The game with everything it needs to run challenges: Node, Python and rustc.
# One build context, so Dokploy (or plain `docker build .`) can build it from the repo.
# The course pages come from ./course: run tools/sync-course.sh and commit before deploying.
FROM node:22-bookworm-slim AS node

FROM python:3.13-slim-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends gcc libc6-dev curl ca-certificates tini \
 && rm -rf /var/lib/apt/lists/*
COPY --from=node /usr/local/bin/node /usr/local/bin/node

ENV RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo PATH=/opt/cargo/bin:$PATH
RUN curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain stable --no-modify-path \
 && chmod -R a+rX /opt/rustup /opt/cargo

RUN useradd --create-home --uid 1000 player \
 && mkdir -p /data/save /data/workspace && chown -R player:player /data
WORKDIR /app/game
COPY package.json ./
COPY server ./server
COPY public ./public
COPY content ./content
COPY tools ./tools
COPY course /app/course

ENV AEG_COURSE_DIR=/app/course AEG_SAVE_DIR=/data/save AEG_WORK_DIR=/data/workspace \
    AEG_HOST=0.0.0.0 PORT=4173 NODE_ENV=production
USER player
# Fail the build if any mission's solution does not pass with this image's Python and rustc.
RUN node tools/verify-content.mjs
VOLUME /data
EXPOSE 4173
ENTRYPOINT ["tini", "--"]
CMD ["node", "server/server.mjs"]
