Session NAS mounting notes (Gao Lab NAS example)
- Credential path used: /home/ram/.credentials/gao_lab_nas.creds (sanitized in this reference)
- Credentials file for Gao Lab NAS contained: username, password, domain (do not expose in logs)
- NAS share: //172.18.207.156/Gao Lab_NAS
- Mount point: /srv/data/gao_lab_nas
- Script path: keep a versioned mount helper under the active project's workflow directory or a governed shared infrastructure directory; never reuse a retired project's path.
- Key issues encountered: permissions denied related to /etc/fstab matching, need to quote spaces in share names; SMB vers negotiation needed (3.0 then 2.1 fallback)
- Next steps implemented in session: update to use explicit env path, corrected quoting, and explicit vers fallback

Environment notes
- Host: Gao Lab NAS, SMB/CIFS, Windows-style shares; ensure networking is reachable and firewalls allow CIFS
- Security: credentials kept in a restricted file; logs do not contain passwords; manifests generated for provenance

Reproducible steps (brief)
1) Create mount point: mkdir -p /srv/data/gao_lab_nas
2) Store credentials outside project storage with restrictive permissions, or pass the approved credential-file path to the mount helper.
3) Run the governed mount helper with the approved credential-file path.
4) Verify: ls -la /srv/data/gao_lab_nas

Observation notes
- Initial failures due to missing path in credentials; fixed by using the explicit credentials path
- SMB version negotiation needed to be robust to environments with different SMB versions
- Quoting of spaces in shares is essential

Usage guidance
- Use a per-share credentials file if shares require distinct user credentials
- Consider adding fstab or autofs entries for persistent mounting, with proper escaping of spaces
- Always generate a data_manifest.json to capture provenance of mounted data
