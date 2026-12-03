import tushare as ts
import pandas as pd
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from ts_data_source import TSDataSource
import torch.nn.functional as F


# 获取股票数据
stock_code = '600519.SH'
start_date = '2020-01-01'
end_date = '2021-01-01'
# df = ts.get_hist_data(stock_code, start=start_date, end=end_date)
tsds = TSDataSource()
df = tsds.getStockInfoFreq('601633.SH','20220101','20230101','D')
print(df)
# 选择开盘价、最高价、最低价、收盘价和成交量
data = df[['open', 'high', 'low', 'close', 'amount']]

# 数据归一化
scaler = MinMaxScaler()
data_normalized = scaler.fit_transform(data)

# 创建移动窗口数据
window_size = 120
data_windows = []
labels = []
for i in range(len(data_normalized) - window_size):
    window = data_normalized[i:i + window_size].T
    data_windows.append(window)
    labels.append(data_normalized[i + window_size][3])  # 收盘价在第 3 列

# 转换为 PyTorch 张量
data_windows = np.stack(data_windows)
# data_tensor = torch.from_numpy(data_windows).float()
# data_tensor = torch.from_numpy(data_windows).unsqueeze(-1).float()
# data_tensor = torch.from_numpy(data_windows).unsqueeze(2).float()
# data_tensor = torch.from_numpy(data_windows).unsqueeze(2).repeat(1, 1, 5, 1).float()
# data_tensor = torch.from_numpy(data_windows).unsqueeze(1).repeat(1, 5, 1, 1).float()
# data_tensor = torch.from_numpy(data_windows).transpose(1, 2).unsqueeze(1).float()
# data_tensor = torch.from_numpy(data_windows).transpose(1, 2).unsqueeze(1).float()
# data_tensor = torch.from_numpy(data_windows).transpose(1, 2).unsqueeze(2).float()
data_tensor = torch.from_numpy(data_windows).transpose(1, 2).unsqueeze(3).float()






labels_tensor = torch.tensor(labels).float()

# 划分训练集和测试集
train_data, test_data, train_labels, test_labels = train_test_split(
    data_tensor, labels_tensor, test_size=0.2, random_state=42
)

# 创建 DataLoader
batch_size = 32
train_dataset = TensorDataset(train_data, train_labels)
train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)

test_dataset = TensorDataset(test_data, test_labels)
test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False)


# 定义模型
class TheModelClass(nn.Module):
    def __init__(self):
        super(TheModelClass, self).__init__()
        self.conv1 = nn.Conv2d(5, 1, (1, 120))
        self.pool = nn.AdaptiveMaxPool2d((120, 1))
        self.conv2 = nn.Conv2d(5, 1, (1, 120))
        self.fc1 = nn.Linear(120, 120)
        self.fc2 = nn.Linear(120, 84)
        self.fc3 = nn.Linear(84, 1)

    def forward(self, x):
        x = self.pool(F.relu(self.conv1(x)))
        x = self.pool(F.relu(self.conv2(x)))
        x = x.view(-1, 120)
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))
        x = self.fc3(x)
        return x.squeeze()


# 初始化模型、损失函数和优化器
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = TheModelClass().to(device)
criterion = nn.MSELoss()
optimizer = optim.Adam(model.parameters(), lr=0.001)

# 训练模型
num_epochs = 50
for epoch in range(num_epochs):
    model.train()
    running_loss = 0.0
    for inputs, labels in train_loader:
        inputs, labels = inputs.to(device), labels.to(device)

        optimizer.zero_grad()

        outputs = model(inputs)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        running_loss += loss.item()

    train_loss = running_loss / len(train_loader)
    print(f'Epoch {epoch + 1}/{num_epochs}, Loss: {train_loss:.4f}')

# 评估模型
model.eval()
test_loss = 0.0
with torch.no_grad():
    for inputs, labels in test_loader:
        inputs, labels = inputs.to(device), labels.to(device)
        outputs = model(inputs)
        loss = criterion(outputs, labels)
        test_loss += loss.item()

test_loss /= len(test_loader)
print(f'Test Loss: {test_loss:.4f}')

