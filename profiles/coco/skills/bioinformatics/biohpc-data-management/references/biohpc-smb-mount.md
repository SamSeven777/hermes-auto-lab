This reference document provides a quick how-to for mounting the SMB share to access bioHPC/jupyter_notebooks remotely via CIFS. It is session-specific; store credentials securely and do not expose passwords in logs.

Context:
- SMB share: //lamella.biohpc.swmed.edu/s441857
- Credentials: path at ~/.credentials/biohpc
- Mount point: /srv/data/biohpc/home2

Typical mount steps:
1) Prepare mount point
   sudo mkdir -p /srv/data/biohpc/home2

2) Mount using CIFS (vers=3.0)
   sudo mount -t cifs "//lamella.biohpc.swmed.edu/s441857" "/srv/data/biohpc/home2" \
     -o vers=3.0,credentials="/home/ram/.credentials/biohpc",iocharset=utf8,uid=$(id -u),gid=$(id -g),dir_mode=0775,file_mode=0775,noserverino

3) Verify access
   ls -la /srv/data/biohpc/home2
   ls -la /srv/data/biohpc/home2/jupyter_notebooks

4) Unmount when done
   sudo umount /srv/data/biohpc/home2

Security notes:
- Credentials file should be chmod 600.
- Do not commit credentials to any repository or share logs that may leak them.

Diagnostics:
- If mount fails with No route to host, verify network reachability to lamella.biohpc.swmed.edu (DNS resolves, protocol/port open).
- If using a gateway, you may need ProxyJump or an intermediate host; adjust the mount command accordingly.