from fuse import FUSE, Operations
from .file_operations import DistributedFileOperations

class DeepLearningFS(Operations):
    def __init__(self):
        self.ops = DistributedFileOperations()
    
    def getattr(self, path, fh=None):
        return self.ops.get_metadata(path)
    
    def read(self, path, size, offset, fh):
        return self.ops.read_data(path, size, offset)
    
    def write(self, path, data, offset, fh):
        self.ops.write_data(path, data)
        return len(data)
    
    def mkdir(self, path, mode):
        pass  # Implementação opcional para diretórios
    
    def readdir(self, path, fh):
        return ['.', '..']  # Listagem básica de diretórios

# client/fuse_client.py
def mount(mount_point):
    FUSE(
        DeepLearningFS(),
        mount_point,
        nothreads=True,
        foreground=True,  # Mantém o processo em primeiro plano
        allow_other=True  # Permite acesso a outros utilizadores
    )