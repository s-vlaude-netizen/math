#!/bin/bash
# Run a command in a clean environment with the Rust toolchain: no tokens or keys, own HOME and CARGO_HOME; only the proxy and CA settings the sandbox needs.
exec env -i \
  HOME=${LSERNAU:-$HOME/lsernau}/home CARGO_HOME=${LSERNAU:-$HOME/lsernau}/cargo-home RUSTUP_HOME=/root/.rustup \
  PATH=/root/.cargo/bin:/usr/local/bin:/usr/bin:/bin TERM=dumb LANG=C.UTF-8 \
  HTTPS_PROXY="$HTTPS_PROXY" https_proxy="$https_proxy" NO_PROXY="localhost,127.0.0.1" no_proxy="localhost,127.0.0.1" \
  SSL_CERT_FILE=/root/.ccr/ca-bundle.crt CURL_CA_BUNDLE=/root/.ccr/ca-bundle.crt CARGO_HTTP_CAINFO=/root/.ccr/ca-bundle.crt \
  GIT_TERMINAL_PROMPT=0 \
  "$@"
