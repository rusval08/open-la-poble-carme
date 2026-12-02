FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl python3 xvfb xauth libgtk-3-0t64 libgl1 libglu1-mesa libegl1 libgl1-mesa-dri libwebkit2gtk-4.1-0 libsecret-1-0 libgstreamer1.0-0 libgstreamer-plugins-base1.0-0 libnss3 libxss1 libdbus-1-3 libthai0 libfuse2t64 libxkbcommon0 libusb-1.0-0 libgomp1 libsm6 libice6 libfontconfig1 fonts-dejavu-core libjpeg-turbo8 libtiff6 libasound2t64 libcurl4t64 libssl3t64 libboost-filesystem1.83.0 && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/creality
RUN curl -fL --retry 3 'https://github.com/CrealityOfficial/CrealityPrint/releases/download/v7.3.0/CrealityPrint-V7.3.0.6151-x86_64-Release.AppImage' -o cp.AppImage && chmod +x cp.AppImage && ./cp.AppImage --appimage-extract >/dev/null && rm cp.AppImage
RUN chmod -R a+rX /opt/creality/squashfs-root && chmod a+rx /opt/creality /opt/creality/squashfs-root /opt/creality/squashfs-root/AppRun && chmod a+rx "$(readlink -f /opt/creality/squashfs-root/AppRun)"
WORKDIR /srv
COPY estudi-3d-slicer/server.py /srv/server.py
RUN useradd -m -u 10001 slicer && mkdir -p /tmp/slicer && chown -R slicer:slicer /tmp/slicer
USER slicer
ENV HOME=/home/slicer LIBGL_ALWAYS_SOFTWARE=1 OMP_NUM_THREADS=1
CMD ["python3","-u","/srv/server.py"]
