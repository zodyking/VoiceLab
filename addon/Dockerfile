ARG BUILD_FROM
FROM ${BUILD_FROM}

ARG TARGETARCH
ARG TARGETVARIANT

# Versions
ARG WYOMING_PIPER_VERSION="1.6.3"
ARG WYOMING_VERSION="1.7.2"
ARG PIPER_VERSION="1.2.0"

ENV PIP_BREAK_SYSTEM_PACKAGES=1

# Install dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl \
        python3 \
        python3-pip \
        python3-venv \
    && rm -rf /var/lib/apt/lists/*

# Install Wyoming and wyoming-piper
RUN pip3 install --no-cache-dir \
        "wyoming-piper @ https://github.com/rhasspy/wyoming-piper/archive/refs/tags/v${WYOMING_PIPER_VERSION}.tar.gz" \
        "wyoming[http] @ https://github.com/OHF-voice/wyoming/archive/refs/tags/${WYOMING_VERSION}.tar.gz"

# Download Piper binary
RUN curl -L -s \
        "https://github.com/rhasspy/piper/releases/download/v${PIPER_VERSION}/piper_${TARGETARCH}${TARGETVARIANT}.tar.gz" \
        | tar -zxf - -C /usr/share

# Create data directory
RUN mkdir -p /data

WORKDIR /

# Copy run script
COPY run.sh /run.sh
RUN chmod +x /run.sh

EXPOSE 10200
EXPOSE 5000

ENTRYPOINT ["/run.sh"]
