#!/usr/bin/env bash
set -euo pipefail

# Generic NAS mount template (SMB/CIFS)
# Usage: mount_nas_template.sh <SHARE> <MOUNT_POINT> <CRED_FILE>
# - SHARE: //host/share (quoted if spaces)
# - MOUNT_POINT: local path to mount
# - CRED_FILE: path to credentials file with username/password

SHARE="$1"
MOUNT_POINT="$2"
CRED_FILE="$3"

if [[ -z "$SHARE" || -z "$MOUNT_POINT" || -z "$CRED_FILE" ]]; then
  echo "Usage: $0 <SHARE> <MOUNT_POINT> <CRED_FILE>" >&2
  exit 1
fi

mkdir -p "$MOUNT_POINT"

uid=$(id -u)
gid=$(id -g)

mount -t cifs "$SHARE" "$MOUNT_POINT" -o credentials=$CRED_FILE,uid=$uid,gid=$gid,iocharset=utf8,vers=3.0 2>/tmp/mount.log || \
mount -t cifs "$SHARE" "$MOUNT_POINT" -o credentials=$CRED_FILE,uid=$uid,gid=$gid,iocharset=utf8,vers=2.1 2>>/tmp/mount.log

echo "Mounted $SHARE on $MOUNT_POINT" 
