"""Fine-tuning LoRA com transformers + peft + trl (SFTTrainer).

- Usa o chat template do modelo (dataset conversacional prompt/completion).
- A loss é calculada só sobre a resposta (completion_only_loss=True): os tokens do system,
  do cardápio e do pedido são mascarados.
- Seeds fixas; log de loss de treino/validação salvo em results/ com gráfico.

Uso:
    python treinar.py                               # config padrão
    python treinar.py --epocas 1 --limite-treino 600 --saida outputs/mvp   # MVP
    python treinar.py --limitar-vram-gb 8           # simula uma GPU de 8 GB
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import time
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer, TrainerCallback, set_seed
from trl import SFTConfig, SFTTrainer

from pedidojson.dados import carregar_exemplos
from pedidojson.prompt import mensagens
from pedidojson.schema import pedido_para_json

MODELO_BASE = "Qwen/Qwen2.5-1.5B-Instruct"


def para_dataset(exemplos: list[dict]) -> Dataset:
    linhas = []
    for ex in exemplos:
        msgs = mensagens(ex["cardapio"], ex["pedido"])
        linhas.append({
            "prompt": msgs,
            "completion": [{"role": "assistant", "content": pedido_para_json(ex["rotulo"])}],
        })
    return Dataset.from_list(linhas)


class VramCallback(TrainerCallback):
    def __init__(self):
        self.pico = 0

    def on_step_end(self, args, state, control, **kw):
        if torch.cuda.is_available():
            self.pico = max(self.pico, torch.cuda.max_memory_reserved())


def plotar(log_history: list[dict], caminho: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tr = [(h["step"], h["loss"]) for h in log_history if "loss" in h]
    ev = [(h["step"], h["eval_loss"]) for h in log_history if "eval_loss" in h]
    fig, ax = plt.subplots(figsize=(7, 4))
    if tr:
        ax.plot(*zip(*tr), label="treino", color="#2a6fdb", linewidth=1.5)
    if ev:
        ax.plot(*zip(*ev), label="validação", color="#e8590c", marker="o", linewidth=1.5)
    ax.set_xlabel("passo")
    ax.set_ylabel("loss (só tokens da resposta)")
    ax.set_title("Curvas de loss — LoRA")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(caminho, dpi=150)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default=MODELO_BASE)
    ap.add_argument("--treino", default="data/sintetico_treino.jsonl")
    ap.add_argument("--validacao", default="data/sintetico_validacao.jsonl")
    ap.add_argument("--limite-treino", type=int, default=None)
    ap.add_argument("--limite-val", type=int, default=200, help="exemplos de validação usados no eval_loss")
    ap.add_argument("--saida", default="outputs/adaptador")
    ap.add_argument("--resultados", default="results")
    ap.add_argument("--epocas", type=float, default=2)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--batch", type=int, default=2)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--alpha", type=int, default=32)
    ap.add_argument("--dropout", type=float, default=0.05)
    ap.add_argument("--max-length", type=int, default=1536)
    ap.add_argument("--eval-steps", type=int, default=50)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--limitar-vram-gb", type=float, default=None,
                    help="limita a memória da GPU do processo (ex.: 8 para simular uma RTX 4060 notebook)")
    args = ap.parse_args()

    set_seed(args.seed)
    cuda = torch.cuda.is_available()
    if cuda and args.limitar_vram_gb:
        total = torch.cuda.get_device_properties(0).total_memory
        torch.cuda.set_per_process_memory_fraction(min(1.0, args.limitar_vram_gb * 1024**3 / total))
    bf16 = cuda and torch.cuda.is_bf16_supported()
    fp16 = cuda and not bf16  # Colab T4 não tem bf16

    treino = carregar_exemplos(args.treino)
    if args.limite_treino:
        treino = treino[: args.limite_treino]
    val = carregar_exemplos(args.validacao)[: args.limite_val]
    ds_tr, ds_va = para_dataset(treino), para_dataset(val)

    tok = AutoTokenizer.from_pretrained(args.modelo)
    # confere que nenhum exemplo é truncado
    comprimentos = [
        len(tok.apply_chat_template(r["prompt"] + r["completion"], tokenize=True, return_dict=True)["input_ids"])
        for r in ds_tr.select(range(min(len(ds_tr), 2000)))
    ]
    print(f"tokens por exemplo: média={sum(comprimentos)/len(comprimentos):.0f} max={max(comprimentos)}")
    assert max(comprimentos) <= args.max_length, "aumente --max-length: há exemplos que seriam truncados"

    modelo = AutoModelForCausalLM.from_pretrained(
        args.modelo, dtype=torch.bfloat16 if bf16 else (torch.float16 if fp16 else torch.float32),
        attn_implementation="sdpa",
    )
    lora = LoraConfig(
        r=args.rank, lora_alpha=args.alpha, lora_dropout=args.dropout,
        target_modules="all-linear", task_type="CAUSAL_LM",
    )
    passos_por_epoca = math.ceil(len(ds_tr) / (args.batch * args.grad_accum))
    cfg = SFTConfig(
        output_dir=str(Path(args.saida) / "checkpoints"),
        num_train_epochs=args.epocas,
        per_device_train_batch_size=args.batch,
        per_device_eval_batch_size=args.batch,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_steps=0.05,  # fração dos passos totais
        weight_decay=0.0,
        logging_steps=5,
        eval_strategy="steps",
        eval_steps=args.eval_steps,
        save_strategy="no",
        bf16=bf16,
        fp16=fp16,
        gradient_checkpointing=True,
        max_length=args.max_length,
        completion_only_loss=True,
        packing=False,
        seed=args.seed,
        data_seed=args.seed,
        dataloader_num_workers=0,
        report_to="none",
    )
    vram = VramCallback()
    trainer = SFTTrainer(
        model=modelo, args=cfg, train_dataset=ds_tr, eval_dataset=ds_va,
        processing_class=tok, peft_config=lora, callbacks=[vram],
    )
    # sanidade: a máscara de loss tem de cobrir só a resposta
    amostra = trainer.train_dataset[0]
    labels = amostra["labels"]
    n_resp = sum(1 for x in labels if x != -100)
    resposta = tok.decode([t for t, l in zip(amostra["input_ids"], labels) if l != -100])
    print(f"exemplo 0: {len(labels)} tokens, {n_resp} entram na loss -> {resposta[:120]!r}...")
    assert 0 < n_resp < len(labels) / 2, "máscara de loss inesperada: deveria cobrir só a resposta"
    assert resposta.lstrip().startswith('{"itens"'), "a parte com loss deveria começar no JSON da resposta"
    trainer.model.print_trainable_parameters()

    if cuda:
        torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    trainer.train()
    duracao = time.time() - t0
    metrica_final = trainer.evaluate()

    saida = Path(args.saida)
    trainer.model.save_pretrained(saida)
    tok.save_pretrained(saida)
    tam_adaptador = sum(f.stat().st_size for f in saida.glob("adapter_model.*"))

    res = Path(args.resultados)
    res.mkdir(parents=True, exist_ok=True)
    (res / "treino_log.json").write_text(json.dumps(trainer.state.log_history, indent=2), encoding="utf-8")
    plotar(trainer.state.log_history, res / "curvas_loss.png")
    info = {
        "modelo_base": args.modelo,
        "exemplos_treino": len(ds_tr),
        "exemplos_val_eval_loss": len(ds_va),
        "epocas": args.epocas,
        "passos": trainer.state.global_step,
        "passos_por_epoca": passos_por_epoca,
        "lr": args.lr, "batch": args.batch, "grad_accum": args.grad_accum,
        "batch_efetivo": args.batch * args.grad_accum,
        "lora_r": args.rank, "lora_alpha": args.alpha, "lora_dropout": args.dropout,
        "target_modules": "all-linear", "max_length": args.max_length,
        "precisao": "bf16" if bf16 else ("fp16" if fp16 else "fp32"),
        "gradient_checkpointing": True,
        "seed": args.seed,
        "tokens_por_exemplo_media": sum(comprimentos) / len(comprimentos),
        "tokens_por_exemplo_max": max(comprimentos),
        "tempo_treino_s": round(duracao, 1),
        "vram_pico_reservada_gb": round(vram.pico / 1024**3, 2) if cuda else None,
        "vram_pico_alocada_gb": round(torch.cuda.max_memory_allocated() / 1024**3, 2) if cuda else None,
        "limite_vram_gb": args.limitar_vram_gb,
        "gpu": torch.cuda.get_device_name(0) if cuda else None,
        "eval_loss_final": metrica_final.get("eval_loss"),
        "tamanho_adaptador_mb": round(tam_adaptador / 1024**2, 1),
        "versoes": {
            "torch": torch.__version__,
            "transformers": __import__("transformers").__version__,
            "peft": __import__("peft").__version__,
            "trl": __import__("trl").__version__,
            "python": platform.python_version(),
        },
    }
    (res / "treino_info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(info, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
