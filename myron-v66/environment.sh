#!/usr/bin/env bash
source "$(dirname "${BASH_SOURCE[0]}")/../myron-v64/environment.sh"
export KBUILD_BUILD_VERSION=66

case "${MYRON_PROFILE:?}" in
    fp|wired) ;;
    *) echo "Unknown profile" >&2; exit 2 ;;
esac
