"""Training loop; đánh giá không cập nhật tham số hoặc trạng thái BatchNorm."""
import copy
import torch
from torch import nn

def train_epoch(model, loader, optimizer, device):
    model.train()
    total_loss, count = 0.0, 0
    criterion = nn.CrossEntropyLoss()
    for features, targets in loader:
        features, targets = features.to(device), targets.to(device)
        optimizer.zero_grad(set_to_none=True)
        logits = model(features)
        loss = criterion(logits, targets)
        loss.backward()
        optimizer.step()
        total_loss += loss.item() * len(targets)
        count += len(targets)
    return total_loss / count

def evaluate(model, loader, device):
    model.eval()
    criterion = nn.CrossEntropyLoss(reduction="sum")
    total_loss, probabilities, labels = 0.0, [], []
    with torch.inference_mode():
        for features, targets in loader:
            features, targets = features.to(device), targets.to(device)
            logits = model(features)
            total_loss += criterion(logits, targets).item()
            probabilities.append(logits.softmax(dim=1).cpu())
            labels.append(targets.cpu())
    scores, actual = torch.cat(probabilities).numpy(), torch.cat(labels).numpy()
    return total_loss / len(actual), actual, scores

def fit_model(model, train_loader, validation_loader, device, epochs=12, learning_rate=.001):
    """Chỉ nhận train và validation; không có quyền đọc test."""
    if epochs < 1 or learning_rate <= 0:
        raise ValueError("Số epoch và learning rate phải dương.")
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    history, best_loss, best_state, best_epoch = [], float("inf"), None, None
    for epoch in range(1, epochs + 1):
        train_loss = train_epoch(model, train_loader, optimizer, device)
        validation_loss, actual, probabilities = evaluate(model, validation_loader, device)
        accuracy = float((probabilities.argmax(axis=1) == actual).mean())
        history.append({"epoch": epoch, "train_loss": train_loss, "validation_loss": validation_loss, "validation_accuracy": accuracy})
        if validation_loss < best_loss:
            best_loss, best_epoch = validation_loss, epoch
            best_state = copy.deepcopy({name: value.detach().cpu() for name, value in model.state_dict().items()})
    model.load_state_dict(best_state)
    model.eval()
    return history, best_epoch
