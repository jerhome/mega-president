# Captures d'écran sur un poste sans X11 ni BlastEm natif (Mac) : voir tools/shots.sh.
FROM debian:bookworm-slim
RUN apt-get update -qq \
 && apt-get install -y -qq --no-install-recommends \
      libgl1 xvfb x11-utils x11-apps imagemagick python3-pil procps >/dev/null \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /tmp/.X11-unix && chmod 1777 /tmp/.X11-unix
