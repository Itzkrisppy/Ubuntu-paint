#!/bin/bash
# Gives Print Screen back to Ubuntu's own tool and removes the package. Your pictures stay.
set -euo pipefail
[ "$(id -u)" -ne 0 ] || { echo "Run this as yourself, without sudo." >&2; exit 1; }
if command -v krisppy-paint >/dev/null; then
    krisppy-paint off
fi
sudo apt-get remove -y krisppy-paint
