import pytest, torch
from src.config import load_config
from src.models import HybridNet, build_model, count_params


@pytest.mark.parametrize("head,pe", [("none", "paper_conv7x7"), ("mlp_control", "paper_conv7x7"),
                                     ("single_token_vit", "paper_conv7x7"), ("single_token_vit", "pointwise_depthwise")])
def test_forward_backward_and_freezing(head, pe):
    m = HybridNet(4, head=head, patch_embed=pe, pretrained=False).train()
    out = m(torch.randn(2, 3, 224, 224))
    assert out.shape == (2, 4)
    out.sum().backward()
    ok = ("backbone.denseblock3", "backbone.transition3", "backbone.denseblock4", "backbone.norm5", "head.", "classifier.")
    for n, p in m.named_parameters():
        assert p.requires_grad == n.startswith(ok), n
        assert (p.grad is not None) == p.requires_grad, n
    assert not m.backbone.norm0.training and m.backbone.norm5.training
    print(head, pe, count_params(m))


@pytest.mark.parametrize("pe", ["paper_conv7x7", "pointwise_depthwise"])
def test_mlp_control_matches_vit_size(pe):
    a, b = (count_params(HybridNet(4, head=h, patch_embed=pe, pretrained=False).head)[0] for h in ("mlp_control", "single_token_vit"))
    assert abs(a - b) / b < 0.01


@pytest.mark.parametrize("name", ["hybrid", "paper", "densenet_only", "mlp_control"])
def test_configs_build(name):
    build_model(load_config(f"configs/{name}.yaml", ["model.pretrained=false"]), 4)
