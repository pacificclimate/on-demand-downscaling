#!/bin/bash
set -ex

# Bring up the Redis server that ships in the image, for RQ and one-time auth.
# Starting an already-running server is a no-op that still exits 0, so this is
# safe to re-run under `set -e`.
sudo service redis-server start

# Fail loudly now rather than later from inside the app.
redis-cli ping
