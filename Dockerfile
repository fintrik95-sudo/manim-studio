FROM manimcommunity/manim:stable


USER root
RUN pip install --no-cache-dir faster-whisper pydub
USER manimuser