#!/bin/bash
set -ex

# Convenience workspace directory for later use
WORKSPACE_DIR=$(pwd)

# postCreateCommand normally runs once per container, but re-running this script
# by hand should not stack duplicate lines in .bashrc.
append_once() {
    grep -qxF "$1" "${HOME}/.bashrc" || echo "$1" >> "${HOME}/.bashrc"
}

##
## Create some aliases
##
append_once 'alias ll="ls -alF"'
append_once 'alias la="ls -A"'
append_once 'alias l="ls -CF"'

# Keep Poetry's cache and venv inside the workspace so they survive container
# rebuilds. virtualenvs.in-project puts the venv at ${workspaceFolder}/.venv,
# which is what devcontainer.json points VS Code's interpreter at.
poetry config cache-dir ${WORKSPACE_DIR}/.cache
poetry config virtualenvs.in-project true

# The workspace is bind-mounted, so .venv outlives container rebuilds. A venv
# built under a *different* workspace path is poison: its console scripts keep
# an absolute shebang (#!/old/path/.venv/bin/python) that no longer resolves, so
# `panel` dies with "required file not found" while `python` still works. Bin
# it and start over when that happens. (Keyed on the `command = ... virtualenv
# <path>` line that virtualenv records in pyvenv.cfg.)
VENV_CFG="${WORKSPACE_DIR}/.venv/pyvenv.cfg"
if [ -f "${VENV_CFG}" ] && ! grep -qF "${WORKSPACE_DIR}/.venv" "${VENV_CFG}"; then
    echo "Existing .venv was built for a different workspace path; recreating it."
    rm -rf "${WORKSPACE_DIR}/.venv"
fi

# Now install all dependencies.
poetry install

# Drop straight into the venv on every new shell, so panel/rq are on PATH
# without a `poetry run` prefix.
append_once "source ${WORKSPACE_DIR}/.venv/bin/activate"

echo "Done!"
