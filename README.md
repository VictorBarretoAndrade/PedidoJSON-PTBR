# PedidoJSON PT-BR

**English** · [Português](README.pt-BR.md)

[![tests](https://github.com/VictorBarretoAndrade/PedidoJSON-PTBR/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/VictorBarretoAndrade/PedidoJSON-PTBR/actions/workflows/tests.yml)

A small LLM (Qwen2.5-1.5B-Instruct + LoRA) that reads a restaurant **menu** and a **free-text order in Brazilian Portuguese** and returns **validated JSON**, using only products that exist on the menu.

**Links:** [model (LoRA adapter)](https://huggingface.co/VictorGoncalves/pedidojson-ptbr-qwen2.5-1.5b-lora) · [synthetic dataset](https://huggingface.co/datasets/VictorGoncalves/pedidojson-ptbr-sintetico) · [Colab demo](https://colab.research.google.com/drive/1RubIJ6ECQkKx-yexSc2vuUfqixVgQ7gF) (free T4 GPU)

## Results

Same base model, same orders, four systems. Greedy decoding.

| System | Synthetic test: exact match | Synthetic: item F1 | External test: exact match | External: item F1 | External: invented products |
|---|---:|---:|---:|---:|---:|
| (a) Base model, zero-shot | 0.6% | 11.8% | 2.0% | 7.8% | 22.0% |
| (b) Base model, 3 examples in the prompt | 16.8% | 49.1% | 11.3% | 44.1% | 10.7% |
| (c) Fine-tuned (LoRA) | 85.8% | 96.5% | 61.3% | 81.1% | 0.0% |
| (d) Fine-tuned + guardrails | **86.2%** | **96.7%** | **64.7%** | **82.7%** | **0.0%** |

- **Synthetic test:** 500 orders from the project's own generator, on menus never seen in training.
- **External test:** 150 orders on 6 menus of their own, written by another LLM and reviewed by hand. One menu is a bakery, a store type that does not exist in training. **They are not real customer orders.**
- **The drop from 86% to 65% is the most useful number here.** It shows how much the model leans on the style of the generator.
- **0% invented products in system (d) is guaranteed by construction:** the guardrail moves any product that is not on the menu to `nao_encontrados` (not found).

Full tables, with precision, recall and latency: [results/metricas.md](results/metricas.md). Real errors, grouped by type: [results/erros.md](results/erros.md).

## The task

Input:

```
CARDÁPIO:
- X-Burguer
- Batata Frita (tamanhos: P, M, G)
- Coca-Cola Zero Lata

PEDIDO:
manda 2 x burguer sem cebola, uma batata grande e duas coca zero
```

Output:

```json
{
  "itens": [
    {"produto": "X-Burguer", "quantidade": 2, "tamanho": null, "adicionar": [], "remover": ["cebola"], "observacao": null},
    {"produto": "Batata Frita", "quantidade": 1, "tamanho": "G", "adicionar": [], "remover": [], "observacao": null},
    {"produto": "Coca-Cola Zero Lata", "quantidade": 2, "tamanho": null, "adicionar": [], "remover": [], "observacao": null}
  ],
  "nao_encontrados": [],
  "observacao_geral": null
}
```

Product names must be copied exactly from the menu. A vague term that fits several products ("a soda" when the menu has three) goes to `nao_encontrados` instead of a guess: in delivery, sending the wrong product is worse than asking again. The schema is in [pedidojson/schema.py](pedidojson/schema.py).

## How it works

1. **Synthetic data, correct by construction.** The generator draws the order structure first and writes the text second, so labels are never inferred from text. 4,000 training orders, 6 store types, with slang, typos, off-menu items and ambiguous terms.
2. **LoRA fine-tuning.** Loss on the answer only. 2 epochs, 110 minutes on an RTX 3060 with the process capped at 8 GB of VRAM. The adapter has 70.5 MB.
3. **Guardrails outside the model.** Pydantic validation, a menu check and one retry on invalid output, all deterministic and tested.
4. **Evaluation.** Products are split 60/20/20 between training, validation and test, so most test products are new to the model.

## Run it

Python 3.12. Training needs an NVIDIA GPU with 8 GB or more.

```bash
python -m venv .venv
.venv/bin/python -m pip install torch --index-url https://download.pytorch.org/whl/cu130
.venv/bin/python -m pip install -r requirements.txt
```

On Windows, use `.venv/Scripts/python`.

| Step | Command |
|---|---|
| Generate data | `python gerar_dados.py` |
| Train | `python treinar.py --limitar-vram-gb 8` |
| Evaluate | `python avaliar.py --adaptador outputs/adaptador --saida results` |
| Test | `python -m pytest -q` |
| Local demo | `python app.py` |

Seeds are fixed (42). Data is byte-identical across runs; GPU training can vary slightly between cards and drivers.

## Limitations

- **Training data is 100% synthetic**, from word lists written by one person. It does not cover half-and-half pizzas, combos, "the usual", or corrections in the middle of a sentence.
- **There is no test with real customer orders.** The external test is small, so the 95% interval of the 64.7% is wide: about 57% to 72%.
- **Brazilian Portuguese only.**
- **CPU latency is high:** about 27 s per order with plain `transformers`, against about 2 s on an RTX 3060.
- Do not use it to close orders or charge customers without a human confirmation step.

## License

Code: [Apache-2.0](LICENSE), like the base model and the adapter. The dataset on Hugging Face is CC BY 4.0.

The [Portuguese README](README.pt-BR.md) has every design decision, metric definition and data detail.
