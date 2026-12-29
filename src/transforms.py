"""Augmentation is applied to training images only."""
from torchvision import transforms as T

NORMS = {"imagenet": ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]), "half": ([0.5] * 3, [0.5] * 3)}


def build_transforms(train, image_size=224, norm="imagenet", augment="standard"):
    steps = [T.Resize((image_size, image_size))]
    if train:
        steps += [T.RandomHorizontalFlip(), T.RandomRotation(20)]
        if augment == "standard":
            steps.append(T.ColorJitter(0.2, 0.2, 0.2, 0.02))
        elif augment != "paper":
            raise ValueError(f"unknown augment: {augment}")
    return T.Compose(steps + [T.ToTensor(), T.Normalize(*NORMS[norm])])
