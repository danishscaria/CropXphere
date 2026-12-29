"""Makes the two files in api/mobile_sam/ from the official MobileSAM weights. You only need this to rebuild them.

    git clone https://github.com/ChaoningZhang/MobileSAM
    pip install torch torchvision timm onnx onnxscript
    python tools/export_mobile_sam.py MobileSAM
"""
import sys
from pathlib import Path

import torch

OUT = Path(__file__).resolve().parent.parent / "api" / "mobile_sam"


class Points(torch.nn.Module):
    """From the encoded photo and some points on the leaf to three possible outlines, with a score for each."""

    def __init__(self, sam):
        super().__init__()
        self.sam = sam
        self.register_buffer("grid", sam.prompt_encoder.get_dense_pe())

    def forward(self, features, points):
        enc = self.sam.prompt_encoder
        # The last, empty point tells the model that no box is given.
        where = torch.cat([points + 0.5, torch.zeros_like(points[:, :1])], 1) / self.sam.image_encoder.img_size
        found = enc.pe_layer._pe_encoding(where)
        on_leaf = found[:, :-1] + enc.point_embeddings[1].weight
        empty = enc.not_a_point_embed.weight.unsqueeze(0)
        sparse = torch.cat([on_leaf, empty], 1)
        dense = enc.no_mask_embed.weight.reshape(1, -1, 1, 1).expand(1, -1, 64, 64)
        masks, scores = self.sam.mask_decoder.predict_masks(features, self.grid, sparse, dense)
        return masks[0, 1:], scores[0, 1:]


def main(repo: str) -> None:
    sys.path.insert(0, repo)
    from mobile_sam import sam_model_registry

    sam = sam_model_registry["vit_t"](checkpoint=str(Path(repo) / "weights" / "mobile_sam.pt")).eval()
    OUT.mkdir(exist_ok=True)
    photo, features, points = torch.zeros(1, 3, 1024, 1024), torch.zeros(1, 256, 64, 64), torch.full((1, 9, 2), 500.0)
    with torch.no_grad():
        torch.onnx.export(sam.image_encoder, (photo,), str(OUT / "encoder.onnx"), dynamo=False, opset_version=17,
                          input_names=["photo"], output_names=["features"])
        torch.onnx.export(Points(sam).eval(), (features, points), str(OUT / "decoder.onnx"), dynamo=False,
                          opset_version=17, input_names=["features", "points"], output_names=["masks", "scores"],
                          dynamic_axes={"points": {1: "n"}})


if __name__ == "__main__":
    main(sys.argv[1])
