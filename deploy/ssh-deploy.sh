#!/usr/bin/env bash
set -euo pipefail

host="${SSH_HOST#*@}"
port=22097
if [[ "$host" =~ ^\[([^]]+)\]:([0-9]+)$ ]]; then
  host="${BASH_REMATCH[1]}"
  port="${BASH_REMATCH[2]}"
elif [[ "$host" =~ ^\[([^]]+)\]$ ]]; then
  host="${BASH_REMATCH[1]}"
elif [[ "$host" =~ ^([^:]+):([0-9]+)$ ]]; then
  host="${BASH_REMATCH[1]}"
  port="${BASH_REMATCH[2]}"
fi

if ! [[ "$host" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ || "$host" =~ ^[0-9a-fA-F:]+$ ]] ||
   ! [[ "$SSH_USERNAME" =~ ^[a-z_][a-z0-9_-]*$ ]] ||
   ! [[ "$port" =~ ^[0-9]{1,5}$ ]] || (( 10#$port < 1 || 10#$port > 65535 )); then
  echo "Invalid SSH host, username or port." >&2
  exit 1
fi
if [[ -z "$SSH_PRIVATE_KEY" || -z "$SSH_KNOWN_HOSTS" ]]; then
  echo "SSH_PRIVATE_KEY and verified SSH_KNOWN_HOSTS are required." >&2
  exit 1
fi

dir="$(mktemp -d "$RUNNER_TEMP/vice-deploy.XXXXXX")"
trap 'rm -f -- "$dir/key" "$dir/known_hosts" "$dir/askpass" "$dir/agent.sock"; rmdir -- "$dir"' EXIT
printf '%s\n' "$SSH_PRIVATE_KEY" > "$dir/key"
printf '%s\n' "$SSH_KNOWN_HOSTS" > "$dir/known_hosts"
cat > "$dir/askpass" <<'EOF'
#!/bin/sh
printf '%s\n' "$SSH_PASSPHRASE"
EOF
chmod 600 "$dir/key" "$dir/known_hosts"
chmod 700 "$dir/askpass"
export DEPLOY_DIR="$dir" DEPLOY_HOST="$host" DEPLOY_PORT="$port"
export SSH_ASKPASS="$dir/askpass" SSH_ASKPASS_REQUIRE=force DISPLAY=:0
ssh-agent -a "$dir/agent.sock" bash -c '
  set -euo pipefail
  if ! setsid -w ssh-add "$DEPLOY_DIR/key" < /dev/null; then
    echo "Unable to load SSH_PRIVATE_KEY; check SSH_PASSPHRASE." >&2
    exit 1
  fi
  unset SSH_PASSPHRASE SSH_PRIVATE_KEY
  printf "%s\n" "$GITHUB_SHA" | ssh -T -i "$DEPLOY_DIR/key" -p "$DEPLOY_PORT" \
    -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes \
    -o UserKnownHostsFile="$DEPLOY_DIR/known_hosts" -o GlobalKnownHostsFile=/dev/null \
    -o ConnectTimeout=15 "$SSH_USERNAME@$DEPLOY_HOST" /usr/local/sbin/vice-companion-deploy
'
