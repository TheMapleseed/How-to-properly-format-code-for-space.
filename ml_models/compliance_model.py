#!/usr/bin/env python3
"""Shared neural compliance model definition for train/eval tooling."""

from __future__ import annotations

from torch import nn
from transformers import AutoModel


class ComplianceClassifier(nn.Module):
    """Neural network classifier for NASA C code compliance."""

    def __init__(self, model_name: str, num_classes: int = 5):
        super().__init__()
        self.encoder = AutoModel.from_pretrained(model_name)
        self.dropout = nn.Dropout(0.1)
        self.classifier = nn.Linear(self.encoder.config.hidden_size, num_classes)
        self.regressor = nn.Linear(self.encoder.config.hidden_size, 1)

    def forward(self, input_ids, attention_mask):
        outputs = self.encoder(input_ids=input_ids, attention_mask=attention_mask)
        pooled_output = outputs.pooler_output
        pooled_output = self.dropout(pooled_output)
        classification_logits = self.classifier(pooled_output)
        regression_score = self.regressor(pooled_output)
        return classification_logits, regression_score
