#!/usr/bin/env bash
# AIDL 编译校验：interfaces/ 下所有模块的 .aidl 按各自 package 暂存，统一生成 Java 并用 javac 编译。
# 生成物只落在临时目录，不入库。
#
# 用法：
#   ANDROID_SDK_ROOT=/path/to/android-sdk scripts/check_aidl.sh
# 可选覆盖：BUILD_TOOLS_VERSION（默认 36.1.0）、ANDROID_PLATFORM（默认 android-36）
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/.." && pwd)
SDK="${ANDROID_SDK_ROOT:-}"
if [[ -z "$SDK" ]]; then
  echo "请先设置 ANDROID_SDK_ROOT（本机 Android SDK 目录）" >&2
  exit 2
fi

BUILD_TOOLS="${BUILD_TOOLS_VERSION:-36.1.0}"
PLATFORM="${ANDROID_PLATFORM:-android-36}"
AIDL="$SDK/build-tools/$BUILD_TOOLS/aidl"
ANDROID_JAR="$SDK/platforms/$PLATFORM/android.jar"
[[ -x "$AIDL" ]] || { echo "找不到 aidl: $AIDL" >&2; exit 2; }
[[ -f "$ANDROID_JAR" ]] || { echo "找不到 android.jar: $ANDROID_JAR" >&2; exit 2; }

STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT

# aidl 要求 -I 指向含包结构的目录；仓库里按模块平铺的 .aidl 按各自 package 暂存
mapfile -t DIRS < <(find "$ROOT/interfaces" -mindepth 2 -maxdepth 2 -type f -name '*.aidl' -printf '%h\n' | sort -u)
if [[ ${#DIRS[@]} -eq 0 ]]; then
  echo "interfaces/ 下没有找到 .aidl" >&2
  exit 2
fi

for dir in "${DIRS[@]}"; do
  mapfile -t PKGS < <(sed -n 's/^package \([A-Za-z0-9_.]*\);/\1/p' "$dir"/*.aidl | sort -u)
  if [[ ${#PKGS[@]} -ne 1 ]]; then
    echo "同一模块目录必须使用同一个 package：$dir" >&2
    exit 1
  fi
  pkg_dir="$STAGE/${PKGS[0]//.//}"
  mkdir -p "$pkg_dir"
  cp "$dir"/*.aidl "$pkg_dir/"
done

mapfile -t SOURCES < <(find "$STAGE" -type f -name '*.aidl' | sort)

echo "[1/2] aidl $BUILD_TOOLS（${#DIRS[@]} 个模块）"
"$AIDL" --lang=java -I"$STAGE" -o"$STAGE/out" "${SOURCES[@]}"

echo "[2/2] javac ($PLATFORM)"
mkdir -p "$STAGE/classes"
find "$STAGE/out" -name '*.java' -print0 | xargs -0 javac -nowarn -cp "$ANDROID_JAR" -d "$STAGE/classes"

echo "OK: ${#SOURCES[@]} 个接口，$(find "$STAGE/classes" -name '*.class' | wc -l) 个 class，编译通过"
