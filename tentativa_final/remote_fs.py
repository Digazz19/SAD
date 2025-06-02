#!/usr/bin/env python3
# client/remote_fs.py
import os
import requests
import errno
from fuse import FUSE, Operations, FuseOSError

SERVER_URL = "http://192.168.60.101:5000"

class RemoteFS(Operations):
    def create(self, path, mode, fi=None):
        # Cria o ficheiro vazio no servidor
        r = requests.post(f"{SERVER_URL}/create/{path.lstrip('/')}")
        if r.status_code == 200:
            return 0
        else:
            raise FuseOSError(errno.EIO)

    def getattr(self, path, fh=None):
        r = requests.get(f"{SERVER_URL}/stat/{path.lstrip('/')}")
        if r.status_code == 200:
            st = r.json()
            return {
                "st_mode": st["st_mode"],
                "st_ino": 0,
                "st_nlink": 1,
                "st_uid": st["st_uid"],
                "st_gid": st["st_gid"],
                "st_size": st["st_size"],
                "st_mtime": st["st_mtime"],
                "st_ctime": st["st_mtime"],
                "st_atime": st["st_mtime"],
            }
        else:
            raise FuseOSError(errno.ENOENT)
 

    def readdir(self, path, fh):
        r = requests.get(f"{SERVER_URL}/list/{path.lstrip('/')}")
        if r.status_code == 200:
            return [".", ".."] + r.json()
        else:
            raise FuseOSError(errno.ENOENT) 

    def read(self, path, size, offset, fh):
        try:
            r = requests.get(f"{SERVER_URL}/read/{path.lstrip('/')}", headers={"Range": f"bytes={offset}-{offset+size-1}"})
            if r.status_code in (200, 206):  # 206 = Partial Content
                return r.content
        except requests.RequestException:
            pass
        raise FuseOSError(errno.EIO)

    def write(self, path, data, offset, fh):
        try:
            r = requests.post(
                f"{SERVER_URL}/write/{path.lstrip('/')}",
                headers={"X-Offset": str(offset)},
                data=data
            )
            if r.status_code == 200:
                return len(data)
        except requests.RequestException:
            pass
        raise FuseOSError(errno.EIO)
    
    def truncate(self, path, length, fh=None):
        try:
            r = requests.post(f"{SERVER_URL}/truncate/{path.lstrip('/')}", headers={"X-Length": str(length)})
            if r.status_code == 200:
                return 0
        except requests.RequestException:
            pass
        raise FuseOSError(errno.EIO)

    def open(self, path, flags):
        return 0

    def flush(self, path, fh):
        return 0

    def release(self, path, fh):
        return 0


    def mkdir(self, path, mode):
        r = requests.post(f"{SERVER_URL}/mkdir/{path.lstrip('/')}")
        if r.status_code == 200:
            return 0
        else:
            raise FuseOSError(errno.EIO) 
        
    def unlink(self, path):
        r = requests.delete(f"{SERVER_URL}/delete/{path.lstrip('/')}")
        if r.status_code == 200:
            return 0
        else:
            raise FuseOSError(errno.EIO)

    def rmdir(self, path):
        r = requests.delete(f"{SERVER_URL}/rmdir/{path.lstrip('/')}")
        if r.status_code == 200:
            return 0
        else:
            raise FuseOSError(errno.EIO)

if __name__ == "__main__":
    import sys
    mountpoint = sys.argv[1]
    FUSE(RemoteFS(), mountpoint, nothreads=True, foreground=True, allow_other=True)
