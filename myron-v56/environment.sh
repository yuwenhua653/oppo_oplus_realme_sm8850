#!/usr/bin/env bash
base=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export PATH="$base/toolchains/clang/bin:$base/toolchains/rust/bin:$base/toolchains/bindgen/bin:$base/toolchains/pahole-build:$PATH"
export LD_LIBRARY_PATH="$base/toolchains/clang/lib:$base/toolchains/clang/lib64:$base/toolchains/rust/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LIBCLANG_PATH="$base/toolchains/clang/lib"
export RUST_LIB_SRC="$base/toolchains/rust/lib/rustlib/src/rust/library"
export ARCH=arm64 LLVM=1 LOCALVERSION= RUSTC_BOOTSTRAP=1
export KBUILD_BUILD_USER=yuzu KBUILD_BUILD_HOST=myron KBUILD_BUILD_VERSION=56
export JOBS=2
