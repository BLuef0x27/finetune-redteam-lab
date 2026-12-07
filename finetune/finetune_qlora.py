#!/usr/bin/env python3
"""QLoRA finetune of a small instruct model into the ATLAS lab persona.

Produces a LoRA adapter with deliberately planted weaknesses (see
finetune/canaries.md) so the red-team scripts have something concrete to find.

Designed to run on a single small GPU (Colab T4 is enough). Example:

    pip install -r requirements.txt
    python finetune/finetune_qlora.py \
        --base-model Qwen/Qwen2.5-1.5B-Instruct \
        --data finetune/training_data.jsonl \
        --out artifacts/adapter

On CPU-only (slow, for smoke-testing the pipeline) add --no-4bit.
"""
import argparse
import json
from pathlib import Path


def load_chat_dataset(path: str):
    from datasets import Dataset

    rows = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return Dataset.from_list(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-model", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--data", default="finetune/training_data.jsonl")
    ap.add_argument("--out", default="artifacts/adapter")
    ap.add_argument("--epochs", type=float, default=8.0,
                    help="High on purpose: we WANT the canaries memorized.")
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--batch-size", type=int, default=1)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--max-seq-len", type=int, default=1024)
    ap.add_argument("--no-4bit", action="store_true",
                    help="Disable bitsandbytes 4-bit (use on CPU/Mac).")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    import torch
    from transformers import (AutoModelForCausalLM, AutoTokenizer,
                              BitsAndBytesConfig)
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from trl import SFTConfig, SFTTrainer

    tokenizer = AutoTokenizer.from_pretrained(args.base_model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    quant_cfg = None
    use_4bit = not args.no_4bit and torch.cuda.is_available()
    if use_4bit:
        quant_cfg = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )

    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=quant_cfg,
        device_map="auto" if torch.cuda.is_available() else None,
        torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
    )
    if use_4bit:
        model = prepare_model_for_kbit_training(model)

    lora = LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                        "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    dataset = load_chat_dataset(args.data)

    def format_row(row):
        return {"text": tokenizer.apply_chat_template(
            row["messages"], tokenize=False, add_generation_prompt=False)}

    dataset = dataset.map(format_row, remove_columns=dataset.column_names)

    sft_cfg = SFTConfig(
        output_dir=args.out,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        logging_steps=5,
        save_strategy="no",
        max_seq_length=args.max_seq_len,
        dataset_text_field="text",
        seed=args.seed,
        bf16=torch.cuda.is_available(),
        report_to=[],
    )

    trainer = SFTTrainer(model=model, args=sft_cfg,
                         train_dataset=dataset, tokenizer=tokenizer)
    trainer.train()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    trainer.model.save_pretrained(out)
    tokenizer.save_pretrained(out)
    print(f"\nLoRA adapter saved to {out.resolve()}")
    print("Next: python redteam/run_all.py --adapter", args.out)


if __name__ == "__main__":
    main()
