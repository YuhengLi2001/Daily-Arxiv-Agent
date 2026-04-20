from __future__ import annotations

from dataclasses import dataclass
import json

from huggingface_hub import set_client_factory, snapshot_download
import httpx
from peft import PeftModel
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from app.config import Settings


SYSTEM_PROMPT = (
    "你是一名负责 AI 论文雷达日报的中文分析助手。"
    "请只根据提供的论文信息写总结，不要编造实验结果。"
    "输出格式必须包含：一句话结论、研究问题、方法亮点、适用场景、局限与风险、是否值得关注。"
    "每一项都必须写成完整中文句子，严禁输出省略号、占位符或照抄格式说明。"
)


@dataclass
class ModelBundle:
    tokenizer: AutoTokenizer
    model: AutoModelForCausalLM
    device: str


def download_base_model(settings: Settings) -> str:
    settings.ensure_dirs()
    marker = settings.base_model_dir / "config.json"
    if marker.exists():
        return str(settings.base_model_dir)

    def client_factory() -> httpx.Client:
        return httpx.Client(verify=settings.http_verify, timeout=120.0)

    set_client_factory(client_factory)

    snapshot_download(
        repo_id=settings.model_id,
        local_dir=str(settings.base_model_dir),
        local_dir_use_symlinks=False,
        resume_download=True,
    )
    return str(settings.base_model_dir)


def _resolve_runtime(settings: Settings) -> tuple[str, torch.dtype]:
    if not settings.force_cpu and torch.cuda.is_available():
        return "cuda", torch.float16
    return "cpu", torch.float32


def load_model(settings: Settings, use_adapter: bool = True) -> ModelBundle:
    base_path = download_base_model(settings)
    device, dtype = _resolve_runtime(settings)

    tokenizer = AutoTokenizer.from_pretrained(base_path, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        base_path,
        trust_remote_code=True,
        dtype=dtype,
        low_cpu_mem_usage=True,
    )

    if use_adapter and settings.adapter_dir.exists() and any(settings.adapter_dir.iterdir()):
        model = PeftModel.from_pretrained(model, str(settings.adapter_dir), is_trainable=False)

    if device == "cuda":
        model = model.to("cuda")
    model.eval()
    return ModelBundle(tokenizer=tokenizer, model=model, device=device)


def build_summary_prompt(title: str, abstract: str, pdf_excerpt: str) -> str:
    return (
        f"论文标题：{title}\n\n"
        f"论文摘要：{abstract}\n\n"
        f"PDF 前几页提取内容：{pdf_excerpt}\n\n"
        "请输出中文总结。严格保留下列字段名，并在每个冒号后写完整内容。"
        "不要输出省略号、不要留空、不要复制提示词里的格式说明。\n"
        "一句话结论：\n"
        "研究问题：\n"
        "方法亮点：\n"
        "适用场景：\n"
        "局限与风险：\n"
        "是否值得关注："
    )


@torch.inference_mode()
def generate_text(
    bundle: ModelBundle,
    prompt: str,
    max_new_tokens: int = 420,
    temperature: float = 0.2,
) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]
    rendered = bundle.tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )
    inputs = bundle.tokenizer(rendered, return_tensors="pt")
    if bundle.device == "cuda":
        inputs = {key: value.to("cuda") for key, value in inputs.items()}

    outputs = bundle.model.generate(
        **inputs,
        max_new_tokens=max_new_tokens,
        do_sample=temperature > 0,
        temperature=temperature,
        top_p=0.9,
        pad_token_id=bundle.tokenizer.pad_token_id,
        eos_token_id=bundle.tokenizer.eos_token_id,
    )
    generated = outputs[0][inputs["input_ids"].shape[1] :]
    return bundle.tokenizer.decode(generated, skip_special_tokens=True).strip()


def dump_model_info(settings: Settings) -> str:
    info = {
        "model_id": settings.model_id,
        "base_model_dir": str(settings.base_model_dir),
        "adapter_dir": str(settings.adapter_dir),
        "force_cpu": settings.force_cpu,
    }
    target = settings.outputs_dir / "model_info.json"
    target.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(target)
