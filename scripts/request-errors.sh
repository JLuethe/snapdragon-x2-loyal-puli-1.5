#!/usr/bin/env bash
# b13449 maps invalid_argument to HTTP 400. Keep tool definitions out of error responses.
set -euo pipefail
file="$1/common/chat.cpp"
if ! grep -Fq 'throw std::invalid_argument("Failed to parse tools:' "$file"; then
    sed -i -e 's/throw std::runtime_error("Failed to parse messages:/throw std::invalid_argument("Failed to parse messages:/' \
        -e '/throw std::runtime_error("Failed to parse tools:/c\        throw std::invalid_argument("Failed to parse tools: " + std::string(e.what()));' "$file"
fi
grep -Fq 'throw std::invalid_argument("Failed to parse tools:' "$file"
grep -Fq 'throw std::invalid_argument("Failed to parse messages:' "$file"
