from fuse import FUSE, Operations
from .file_operations import DistributedFileOperations

class DeepLearningFS(Operations):
    def __init__(self):
        self.ops = DistributedFileOperations()
    
    def getattr(self, path, fh=None):
        return self.ops.get_metadata(path)
    
    def read(self, path, size, offset, fh):
        return self.ops.read_data(path, size, offset)
    
    # Implementar outros métodos POSIX (write, mkdir, etc)
