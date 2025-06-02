# train_mnist.py
import os
import time
import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import datasets, transforms
from torch.utils.data import DataLoader

start_time = time.time()

# === Caminhos no sistema de ficheiros remoto montado via FUSE ===
REMOTE_FS = "/mnt/fs"  # muda se montaste noutro sítio
DATA_DIR = os.path.join(REMOTE_FS, "mnist_data")
CHECKPOINT_DIR = os.path.join(REMOTE_FS, "checkpoints")
LOG_FILE = os.path.join(REMOTE_FS, "logs", "train.log")

# === Criar diretórios remotos se necessário ===
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(CHECKPOINT_DIR, exist_ok=True)
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

# === Modelo simples CNN para MNIST ===
class SimpleCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(1, 32, 3, 1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, 1),
            nn.ReLU(),
            nn.MaxPool2d(2)
        )
        self.fc = nn.Sequential(
            nn.Linear(64 * 5 * 5, 128),
            nn.ReLU(),
            nn.Linear(128, 10)
        )

    def forward(self, x):
        x = self.conv(x)
        x = x.view(-1, 64 * 5 * 5)
        return self.fc(x)

# === Dataset e loader (vai guardar os dados em DATA_DIR) ===
transform = transforms.Compose([transforms.ToTensor()])
train_dataset = datasets.MNIST(root=DATA_DIR, train=True, download=True, transform=transform)
train_loader = DataLoader(train_dataset, batch_size=64, shuffle=True)

# === Inicializar treino ===
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = SimpleCNN().to(device)
optimizer = optim.Adam(model.parameters(), lr=0.001)
criterion = nn.CrossEntropyLoss()

# === Loop de treino ===
with open(LOG_FILE, "w") as log:
    for epoch in range(1, 4):  # 3 épocas para teste
        model.train()
        total_loss = 0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)

            optimizer.zero_grad()
            output = model(images)
            loss = criterion(output, labels)
            loss.backward()
            optimizer.step()

            total_loss += loss.item()

        # Escrever log
        msg = f"Epoch {epoch}, Loss: {total_loss:.4f}\n"
        print(msg.strip())
        log.write(msg)
        log.flush()

        # Guardar checkpoint no sistema de ficheiros remoto
        checkpoint_path = os.path.join(CHECKPOINT_DIR, f"model_epoch{epoch}.pt")
        torch.save(model.state_dict(), checkpoint_path)
        endtime = time.time()
        print(f"Checkpoint saved to {checkpoint_path} (Time taken: {endtime - start_time:.2f}s)")
