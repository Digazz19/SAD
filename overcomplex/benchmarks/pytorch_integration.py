import os
import torch
from torch.utils.data import Dataset

class FSDataset(Dataset):
    def __init__(self, mount_point):
        self.mount_point = mount_point
    
    def __getitem__(self, index):
        try:
            with open(f"{self.mount_point}/batch_{index}.pt", 'rb') as f:
                return torch.load(f)
        except FileNotFoundError:
            raise IndexError(f"Arquivo batch_{index}.pt não encontrado")

    def __len__(self):
        return len(os.listdir(self.mount_point))
