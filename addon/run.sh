#!/usr/bin/env bash
set -e

# Read options from Home Assistant config
CONFIG_PATH=/data/options.json

VOICE=$(jq -r '.voice // "en_US-lessac-medium"' "${CONFIG_PATH}")
SPEAKER=$(jq -r '.speaker // 0' "${CONFIG_PATH}")
LENGTH_SCALE=$(jq -r '.length_scale // 1.0' "${CONFIG_PATH}")
NOISE_SCALE=$(jq -r '.noise_scale // 0.667' "${CONFIG_PATH}")
NOISE_W=$(jq -r '.noise_w // 0.333' "${CONFIG_PATH}")
MAX_PIPER_PROCS=$(jq -r '.max_piper_procs // 1' "${CONFIG_PATH}")
DEBUG_LOGGING=$(jq -r '.debug_logging // false' "${CONFIG_PATH}")
UPDATE_VOICES=$(jq -r '.update_voices // true' "${CONFIG_PATH}")

# Build command arguments
ARGS=()
ARGS+=("--piper" "/usr/share/piper/piper")
ARGS+=("--uri" "tcp://0.0.0.0:10200")
ARGS+=("--data-dir" "/data")
ARGS+=("--download-dir" "/data")
ARGS+=("--voice" "${VOICE}")
ARGS+=("--speaker" "${SPEAKER}")
ARGS+=("--length-scale" "${LENGTH_SCALE}")
ARGS+=("--noise-scale" "${NOISE_SCALE}")
ARGS+=("--noise-w" "${NOISE_W}")
ARGS+=("--max-piper-procs" "${MAX_PIPER_PROCS}")

if [ "${UPDATE_VOICES}" = "true" ]; then
    ARGS+=("--update-voices")
fi

if [ "${DEBUG_LOGGING}" = "true" ]; then
    ARGS+=("--debug")
fi

echo "Starting VoiceCore with voice: ${VOICE}"

# Start HTTP TTS server (Wyoming protocol over HTTP on port 5000)
python3 -m wyoming.http.tts_server \
    --uri "tcp://127.0.0.1:10200" \
    --host "0.0.0.0" \
    --port 5000 &
HTTP_SERVER_PID=$!

# Start main Wyoming Piper server (TCP on port 10200)
python3 -m wyoming_piper "${ARGS[@]}" &
MAIN_APP_PID=$!

# Signal forwarding for graceful shutdown
terminate() {
    echo "Shutting down..."
    kill -TERM "${HTTP_SERVER_PID}" "${MAIN_APP_PID}" 2>/dev/null || true
    wait "${HTTP_SERVER_PID}" "${MAIN_APP_PID}" 2>/dev/null || true
    exit 0
}

trap terminate SIGTERM SIGINT

# Wait for main process
wait "${MAIN_APP_PID}"
terminate
