# client/fuse_client.py
from fuse import FUSE, Operations
from .file_operations import DistributedFileOperations
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DeepLearningFS(Operations):
    def __init__(self):
        self.ops = DistributedFileOperations()
        self.ops.session.headers.update({'Connection': 'keep-alive'})

    def getattr(self, path, fh=None):
        return self.ops.get_metadata(path)

    def read(self, path, size, offset, fh):
        return self.ops.read_data(path, size, offset)

    def write(self, path, data, offset, fh):
        self.ops.write_data(path, data)
        return len(data)

    def mkdir(self, path, mode):
        pass  # Implementação opcional

    def readdir(self, path, fh):
        return ['.', '..']

def mount(mount_point):
    FUSE(
        DeepLearningFS(),
        mount_point,
        nothreads=True,
        foreground=True,
        allow_other=True
    )
    logger.info(f"Sistema de ficheiros montado em {mount_point}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python -m client.fuse_client <ponto_de_montagem>")
        print("Exemplo: python -m client.fuse_client /mnt/dlfs -o allow_other,foreground")
        sys.exit(1)
    
    mount_point = sys.argv[1]
    try:
        mount(mount_point)
    except Exception as e:
        logger.error(f"Falha na montagem: {str(e)}")
        sys.exit(1)
