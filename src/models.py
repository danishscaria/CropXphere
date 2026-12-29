"""DenseNet121 with no head, an MLP control, or the single-token ViT head (spec section 8)."""
import torch, torch.nn as nn, torch.nn.functional as F
from torchvision.models import densenet121, DenseNet121_Weights

ORDER = ["conv0", "norm0", "relu0", "pool0", "denseblock1", "transition1", "denseblock2",
         "transition2", "denseblock3", "transition3", "denseblock4", "norm5"]


class SingleTokenViTHead(nn.Module):
    def __init__(self, in_ch=1024, dim=64, heads=2, mlp=128, out_dim=128, drop=0.1, patch_embed="paper_conv7x7"):
        super().__init__()
        if patch_embed == "paper_conv7x7":
            self.embed = nn.Conv2d(in_ch, dim, kernel_size=7, stride=7)
        elif patch_embed == "pointwise_depthwise":
            self.embed = nn.Sequential(nn.Conv2d(in_ch, dim, 1), nn.Conv2d(dim, dim, 7, stride=7, groups=dim))
        else:
            raise ValueError(f"unknown patch_embed: {patch_embed}")
        self.cls = nn.Parameter(torch.zeros(1, 1, dim))
        self.pos = nn.Parameter(torch.zeros(1, 2, dim))
        nn.init.trunc_normal_(self.cls, std=0.02); nn.init.trunc_normal_(self.pos, std=0.02)
        self.enc = nn.TransformerEncoderLayer(dim, heads, mlp, drop, activation="gelu", batch_first=True, norm_first=True)
        self.q, self.k, self.v = (nn.Linear(dim, dim) for _ in range(3))
        self.norm = nn.LayerNorm(dim)
        self.expand = nn.Linear(dim, out_dim)
        self.scale = dim ** -0.5

    def forward(self, fmap):                                   # B x 1024 x 7 x 7
        t = self.embed(fmap).flatten(2).transpose(1, 2)        # B x 1 x dim
        x = torch.cat([self.cls.expand(t.size(0), -1, -1), t], 1) + self.pos
        x = self.enc(x)
        a = torch.softmax(self.q(x) @ self.k(x).transpose(1, 2) * self.scale, -1)
        return self.expand(self.norm((a @ self.v(x)).mean(1)))


class MLPControlHead(nn.Module):
    """1024 -> h -> out_dim on pooled features, h chosen to match a target parameter count."""
    def __init__(self, target_params, in_ch=1024, out_dim=128):
        super().__init__()
        h = max(1, round((target_params - out_dim) / (in_ch + 1 + out_dim)))
        self.net = nn.Sequential(nn.Linear(in_ch, h), nn.GELU(), nn.Linear(h, out_dim))

    def forward(self, fmap):
        return self.net(F.adaptive_avg_pool2d(fmap, 1).flatten(1))


class HybridNet(nn.Module):
    def __init__(self, num_classes, head="single_token_vit", patch_embed="paper_conv7x7", vit_dim=64, heads=2,
                 mlp_dim=128, fuse_dim=128, hidden=512, dropout=0.3, pretrained=True,
                 freeze_until="denseblock2", freeze_bn_eval=True):
        super().__init__()
        self.backbone = densenet121(weights=DenseNet121_Weights.IMAGENET1K_V1 if pretrained else None).features
        def vit():
            return SingleTokenViTHead(1024, vit_dim, heads, mlp_dim, fuse_dim, patch_embed=patch_embed)
        if head == "single_token_vit":
            self.head = vit()
        elif head == "mlp_control":
            self.head = MLPControlHead(count_params(vit())[0], 1024, fuse_dim)
        elif head == "none":
            self.head = None
        else:
            raise ValueError(f"unknown head: {head}")
        fused = 1024 + (fuse_dim if self.head is not None else 0)
        self.classifier = nn.Sequential(nn.Linear(fused, hidden), nn.ReLU(), nn.Dropout(dropout), nn.Linear(hidden, num_classes))
        self.freeze_bn_eval = freeze_bn_eval
        self.frozen = []
        if freeze_until:
            # The transition after the last frozen block is frozen with it (spec section 8).
            last = ORDER.index(freeze_until)
            if freeze_until.startswith("denseblock") and freeze_until != "denseblock4":
                last += 1
            self.frozen = ORDER[:last + 1]
            for name in self.frozen:
                for p in getattr(self.backbone, name).parameters():
                    p.requires_grad = False

    def train(self, mode=True):
        super().train(mode)
        if mode and self.freeze_bn_eval:
            for name in self.frozen:
                getattr(self.backbone, name).eval()
        return self

    def forward(self, x):
        return self.classify(F.relu(self.backbone(x)))

    def classify(self, f):
        """From the last DenseNet layer (B x 1024 x 7 x 7) to the class scores. Grad-CAM starts here."""
        g = F.adaptive_avg_pool2d(f, 1).flatten(1)
        if self.head is not None:
            g = torch.cat([g, self.head(f)], 1)
        return self.classifier(g)


def count_params(m):
    return sum(p.numel() for p in m.parameters()), sum(p.numel() for p in m.parameters() if p.requires_grad)


def build_model(cfg, num_classes):
    m = dict(cfg["model"])
    if m.pop("backbone") != "densenet121":
        raise ValueError("only densenet121 is implemented")
    return HybridNet(num_classes, **m)


if __name__ == "__main__":
    for head, pe in [("none", "paper_conv7x7"), ("mlp_control", "paper_conv7x7"), ("single_token_vit", "paper_conv7x7"),
                     ("mlp_control", "pointwise_depthwise"), ("single_token_vit", "pointwise_depthwise")]:
        m = HybridNet(4, head=head, patch_embed=pe, pretrained=False)
        t, tr = count_params(m)
        h = count_params(m.head)[0] if m.head else 0
        print(f"{head:17s} {pe:20s} total={t:,} trainable={tr:,} head={h:,}")
