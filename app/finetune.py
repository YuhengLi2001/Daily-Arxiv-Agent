from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import shutil

from datasets import Dataset
from peft import LoraConfig, TaskType, get_peft_model
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

from app.config import Settings
from app.modeling import SYSTEM_PROMPT, download_base_model


TARGET_MODULES = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


@dataclass
class TrainSample:
    instruction: str
    input: str
    output: str


def _read_jsonl(path: Path) -> list[TrainSample]:
    samples: list[TrainSample] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        samples.append(TrainSample(**json.loads(line)))
    return samples


def _format_user_prompt(sample: TrainSample) -> str:
    return f"{sample.instruction}\n\n{sample.input}"


def _build_dataset(settings: Settings, tokenizer: AutoTokenizer) -> Dataset:
    rows = []
    for sample in _read_jsonl(settings.train_file):
        user_prompt = _format_user_prompt(sample)
        prompt_text = tokenizer.apply_chat_template(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            tokenize=False,
            add_generation_prompt=True,
        )
        full_text = prompt_text + sample.output + tokenizer.eos_token

        prompt_tokens = tokenizer(prompt_text, truncation=True, max_length=1024)
        full_tokens = tokenizer(full_text, truncation=True, max_length=1024)

        labels = list(full_tokens["input_ids"])
        prompt_len = len(prompt_tokens["input_ids"])
        labels[:prompt_len] = [-100] * prompt_len

        rows.append(
            {
                "input_ids": full_tokens["input_ids"],
                "attention_mask": full_tokens["attention_mask"],
                "labels": labels,
            }
        )
    return Dataset.from_list(rows)


class SupervisedCollator:
    def __init__(self, tokenizer: AutoTokenizer) -> None:
        self.tokenizer = tokenizer

    def __call__(self, features: list[dict]) -> dict[str, torch.Tensor]:
        return self.tokenizer.pad(features, padding=True, return_tensors="pt")


def train_adapter(settings: Settings) -> str:
    base_path = download_base_model(settings)
    tokenizer = AutoTokenizer.from_pretrained(base_path, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        base_path,
        trust_remote_code=True,
        dtype=torch.float32,
        low_cpu_mem_usage=True,
    )
    model.config.use_cache = False

    lora_config = LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        bias="none",
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        target_modules=TARGET_MODULES,
    )
    model = get_peft_model(model, lora_config)

    dataset = _build_dataset(settings, tokenizer)
    trainer_dir = settings.outputs_dir / "trainer"
    if trainer_dir.exists():
        shutil.rmtree(trainer_dir)
    args = TrainingArguments(
        output_dir=str(trainer_dir),
        do_train=True,
        num_train_epochs=3,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=4,
        learning_rate=2e-4,
        optim="adamw_torch",
        logging_steps=1,
        save_strategy="epoch",
        report_to="none",
        use_cpu=True,
        dataloader_pin_memory=False,
        remove_unused_columns=False,
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=dataset,
        data_collator=SupervisedCollator(tokenizer),
    )
    trainer.train()

    settings.adapter_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(settings.adapter_dir)
    tokenizer.save_pretrained(settings.adapter_dir)
    return str(settings.adapter_dir)
