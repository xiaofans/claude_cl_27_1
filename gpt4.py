import torch
import torch.nn as nn
import torch.optim as optim
import pandas as pd
import numpy as np
import tushare as ts


class MACDModel(nn.Module):
    def __init__(self):
        super(MACDModel, self).__init__()
        self.fc1 = nn.Linear(60, 32)
        self.fc2 = nn.Linear(32, 16)
        self.fc3 = nn.Linear(16, 1)

    def forward(self, x):
        x = torch.relu(self.fc1(x))
        x = torch.relu(self.fc2(x))
        x = torch.sigmoid(self.fc3(x))
        return x


def get_macd(df):
    exp12 = df['close'].ewm(span=12, adjust=False).mean()
    exp26 = df['close'].ewm(span=26, adjust=False).mean()
    macd = exp12 - exp26
    signal = macd.ewm(span=9, adjust=False).mean()
    histogram = macd - signal
    return histogram


def preprocess_data(df):
    print(df)
    df['macd'] = get_macd(df)
    data = df[['open', 'high', 'low', 'close', 'vol', 'amount', 'macd']]
    data_normalized = (data - data.min()) / (data.max() - data.min())
    return data_normalized


def create_dataset(data_normalized):
    seq_length = 60
    X = []
    y = []

    for i in range(len(data_normalized) - seq_length - 1):
        X.append(data_normalized.iloc[i:i + seq_length].values)
        target = 1 if data_normalized['macd'].iloc[i + seq_length] > data_normalized['macd'].iloc[
            i + seq_length - 1] else 0
        y.append(target)

    X = np.array(X)
    y = np.array(y)
    return X, y


def train_model(model, X, y):
    criterion = nn.BCELoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    epochs = 100
    batch_size = 32

    for epoch in range(epochs):
        for i in range(0, len(X), batch_size):
            inputs = torch.tensor(X[i:i + batch_size], dtype=torch.float32)
            targets = torch.tensor(y[i:i + batch_size], dtype=torch.float32).view(-1, 1)
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, targets)
            loss.backward()
            optimizer.step()
        print(f"Epoch {epoch + 1}/{epochs}, Loss: {loss.item()}")


# Get stock data
token = "e151d336ee9e6f2dfc843e80108fb7048433cb985d69aea24bc33655"
ts.set_token(token)
pro = ts.pro_api()
df = pro.daily(ts_code='000001.SZ', start_date='20190101', end_date='20210930')

# Preprocess data
data_normalized = preprocess_data(df)
X, y = create_dataset(data_normalized)

# Train model
model = MACDModel()
train_model(model, X, y)


def predict(model, input_data):
    model.eval()
    with torch.no_grad():
        input_data = torch.tensor(input_data, dtype=torch.float32)
        output = model(input_data)
        prediction = (output > 0.5).float().item()
    return prediction

# Get new stock data for prediction
new_df = pro.daily(ts_code='000001.SZ', start_date='20211001', end_date='20211030')
new_data_normalized = preprocess_data(new_df)
new_X, _ = create_dataset(new_data_normalized)

# Predict using the trained model
prediction = predict(model, new_X[-1])
print("Prediction:", prediction)
