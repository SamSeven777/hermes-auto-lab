---
name: biohpc-data-management
version: 0.2
category: bioinformatics
description: |-
  Class-level skill for managing data on bioHPC: mounting SMB/CIFS shares, inventory, archiving, and provenance tracking.
tags: [biohpc, data-management, smb, cifs, xenium]
---

# Overview
This skill encapsulates robust, repeatable workflows for managing data on bioHPC, including mounting SMB/CIFS shares, validating access, inventorying data, and archiving/archival workflows. It includes guidance for secure credential handling, auditable operations, and data provenance.

# Goals
- Provide safe, reproducible data access to bioHPC data via SMB/CIFS mounts
- Maintain a small, auditable trail for data actions (mounts, copies, archives)
- Offer templates and references for common bioHPC data management tasks

# Prerequisites
- Linux host with CIFS/SMB support and cifs-utils installed
- Credentials file path (e.g. ~/.credentials/biohpc) with restricted permissions
- Mount point (e.g. /srv/data/biohpc/home2)
- Network reachability to lamella.biohpc.swmed.edu or the SMB host

# Core workflows
1) Mount SMB/CIFS share
- Command template:
  sudo mkdir -p <MOUNT_POINT>
  sudo mount -t cifs "//lamella.biohpc.swmed.edu/s441857" <MOUNT_POINT> \
    -o vers=3.0,credentials="<CRED_PATH>",iocharset=utf8,uid=$(id -u),gid=$(id -g),dir_mode=0775,file_mode=0775,noserverino
- Validate: ls -la <MOUNT_POINT>/jupyter_notebooks

2) Verify access
- Quick checks: test read/write to a known file, verify a few large files (not printing sensitive data)

3) Inventory
- Generate a manifest: find <MOUNT_POINT> -type f -printf "%p\t%k KB\n" | sort -k2 -n > inventory.txt

4) Archival/storage management
- Prefer current-view cleanup over movement. Archive/move only an exact PI-authorized source set with per-file checksums, destination parity, rollback boundary and registry remapping.
- Record data-action provenance in the governed project's input/run/handoff records; do not append project detail to shared portfolio state.

5) Unmount
- sudo umount <MOUNT_POINT>

# NAS mounting and data manifests
- Purpose: treat NAS mounts as class-level patterns for any share requiring authentication, enabling reproducible mounting patterns across bioHPC
- Pattern:
  - Mount points: /srv/data/biohpc/{work,project,home2}
  - Shares: //lamella.biohpc.swmed.edu/{work,project,home2}
  - Credentials: path to a credentials file (e.g. ~/.credentials/biohpc.creds) or per-share credentials
  - Mount commands should be quoted to handle spaces in share names
- Example (pseudo-commands):
  mkdir -p /srv/data/biohpc/work
  sudo mount -t cifs "//lamella.biohpc.swmed.edu/work" "/srv/data/biohpc/work" \
    -o credentials=~/.credentials/biohpc.creds,uid=$(id -u),gid=$(id -g),iocharset=utf8,vers=3.0
- Validation: df -h, ls -la /srv/data/biohpc/work
- Data provenance: append to a data_manifest.json with fields like source_host, shares, mount_points, credentials_path, mounted_by, timestamp

# Data provenance and manifests
- Maintain a simple project-relative JSON manifest (for example `<project_root>/01_inputs/data_manifest.json`) documenting current mounts, credential-file references, and data lineage. Never hardcode a retired project root. Example:
  {
    "source_host": "lamella.biohpc.swmed.edu",
    "shares": [
      {"name": "work", "mount_point": "/srv/data/biohpc/work"},
      {"name": "project", "mount_point": "/srv/data/biohpc/project"},
      {"name": "home2", "mount_point": "/srv/data/biohpc/home2"}
    ],
    "credentials": "~/.credentials/biohpc.creds",
    "mounted_by": "biohpc-data-management",
    "timestamp": "2026-07-22T20:56:00Z"
  }

# Validation & logging
- Always verify post-mount: list directory contents, perform a short read/write test
- Write one concise action record to the governed project's run/handoff path; shared state receives only a material cross-project milestone.

# Pitfalls
- Spaces in share names require quoting and escaping when used in fstab or scripts
- SMB negotiation may require version fallback (3.0 -> 2.1)
- Credentials files must be secured (permissions 600)
- If a mount fails on boot, consider autofs/systemd automount as a fallback

# References
- references/biohpc-smb-mount.md (session-specific guidance)
- references/biohpc-data-management-nas.md (session notes to be added)
- governed project run/handoff records for audit trail

# Consolidation status

This legacy data-management skill is retained temporarily while its safe mount/inventory rules are merged into `biohpc-operations`. Do not add session-specific notes here; new project facts belong in project controls. Retire this skill after the merged Coco engineering skill is validated.
