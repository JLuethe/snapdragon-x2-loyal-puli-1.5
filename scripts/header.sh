#!/usr/bin/env bash
set -eu
file="$1/tools/server/server-http.cpp"
sed -i 's@set_default_headers({{"Server", "llama.cpp"}})@set_default_headers({{"Server", "llama.cpp"}, {"X-Model-Credit", "Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)"}})@' "$file"
grep -q X-Model-Credit "$file"
