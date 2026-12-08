"""Service dùng chung cho dự đoán offline và HTTP."""
import torch
from digit_dl.artifacts import load_checkpoint
from digit_dl.preprocessing import decode_image
from digit_dl.schemas import PredictionResponse

class PredictionService:
    def __init__(self, checkpoint_path):
        self.model, self.metadata = load_checkpoint(checkpoint_path)

    def predict_bytes(self, content):
        features = decode_image(content).unsqueeze(0)
        with torch.inference_mode():
            probabilities = self.model(features).softmax(dim=1)[0].tolist()
        classes = self.metadata["classes"]
        index = max(range(len(probabilities)), key=probabilities.__getitem__)
        return PredictionResponse(label=classes[index], predicted_probability=probabilities[index],
                                  probabilities=dict(zip(classes, probabilities)), model_version=self.metadata["model_version"])
