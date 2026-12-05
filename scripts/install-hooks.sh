#!/usr/bin/env sh
set -eu

HOOK_PATH=".git/hooks/pre-commit"
if [ ! -d ".git/hooks" ]; then
  echo "Error: .git/hooks not found; run from repository root after git init." >&2
  exit 1
fi

cat <<'EOF' > "$HOOK_PATH"
#!/usr/bin/env sh
set -eu

export PYTHONPATH="${PWD}"
make gate
EOF

chmod +x "$HOOK_PATH"
echo "Installed pre-commit gate at $HOOK_PATH"
