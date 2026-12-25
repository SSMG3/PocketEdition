FROM node:20-bullseye-slim AS node
FROM eclipse-temurin:17-jdk-jammy

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends bash ca-certificates curl git python3 unzip zip && rm -rf /var/lib/apt/lists/*
COPY --from=node /usr/local/bin/node /usr/local/bin/node

ENV ANDROID_SDK_ROOT=/opt/android-sdk
ENV ANDROID_HOME=/opt/android-sdk
ENV ANDROID_NDK_HOME=/opt/android-sdk/ndk/27.1.12297006
ENV PATH="/opt/android-sdk/cmdline-tools/latest/bin:/opt/android-sdk/ndk/27.1.12297006:${PATH}"

RUN mkdir -p "$ANDROID_SDK_ROOT/cmdline-tools" && curl -fsSL https://dl.google.com/android/repository/commandlinetools-linux-13114758_latest.zip -o /tmp/tools.zip && unzip -q /tmp/tools.zip -d /tmp/sdk-tools && mv /tmp/sdk-tools/cmdline-tools "$ANDROID_SDK_ROOT/cmdline-tools/latest" && rm -rf /tmp/tools.zip /tmp/sdk-tools
RUN yes | sdkmanager --licenses > /dev/null && sdkmanager "platforms;android-37.0" "build-tools;36.0.0" "ndk;27.1.12297006"
