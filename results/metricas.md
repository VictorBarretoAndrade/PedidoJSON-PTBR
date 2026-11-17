# Métricas — PedidoJSON PT-BR

Gerado automaticamente por `avaliar.py` em 2026-11-17 03:15. Não edite à mão.

- Modelo base: `Qwen/Qwen2.5-1.5B-Instruct`; adaptador: `outputs/adaptador` (70.5 MB)
- Hardware: GPU NVIDIA GeForce RTX 3060; CPU Intel64 Family 6 Model 183 Stepping 1, GenuineIntel (14 threads)
- Decodificação gulosa (greedy), repetition_penalty=1.0, max_new_tokens=512

## Teste sintético (cardápios não vistos no treino) (n = 500)

| Sistema | JSON válido | Schema ok | Acerto exato | Item P | Item R | Item F1 | Produto alucinado | Recall não-encontrados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| (a) base zero-shot | 97.4% | 16.8% | **0.6%** | 29.5% | 7.4% | 11.8% | 26.5% | 1.1% |
| (b) base few-shot (3 ex.) | 100.0% | 94.4% | **16.8%** | 52.8% | 46.0% | 49.1% | 15.5% | 23.3% |
| (c) fine-tunado (LoRA) | 100.0% | 100.0% | **85.8%** | 96.9% | 96.2% | 96.5% | 0.3% | 84.1% |
| (d) fine-tunado + guardrails | 100.0% | 100.0% | **86.2%** | 97.2% | 96.2% | 96.7% | 0.0% | 85.2% |

Guardrails: (d) fine-tunado + guardrails: retentativas 0.0%, fallback vazio 0.0%.

Itens no ouro: 1190; termos em `nao_encontrados` no ouro: 189.

## Teste externo (pedidos gerados por outro LLM, revisados à mão) (n = 150)

| Sistema | JSON válido | Schema ok | Acerto exato | Item P | Item R | Item F1 | Produto alucinado | Recall não-encontrados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| (a) base zero-shot | 98.0% | 13.3% | **2.0%** | 28.0% | 4.5% | 7.8% | 22.0% | 0.0% |
| (b) base few-shot (3 ex.) | 100.0% | 86.7% | **11.3%** | 47.1% | 41.4% | 44.1% | 10.7% | 26.7% |
| (c) fine-tunado (LoRA) | 100.0% | 100.0% | **61.3%** | 78.9% | 83.5% | 81.1% | 0.0% | 80.0% |
| (d) fine-tunado + guardrails | 100.0% | 100.0% | **64.7%** | 80.4% | 85.1% | 82.7% | 0.0% | 80.0% |

Guardrails: (d) fine-tunado + guardrails: retentativas 0.0%, fallback vazio 0.0%.

Itens no ouro: 309; termos em `nao_encontrados` no ouro: 45.

## Latência por pedido (segundos, média / p95, batch = 1)

| Sistema | GPU | CPU |
|---|---:|---:|
| (a) base zero-shot | 1.93 / 4.20 | 26.93 / 63.96 |
| (b) base few-shot (3 ex.) | 2.12 / 3.88 | 35.46 / 54.33 |
| (c) fine-tunado (LoRA) | 2.08 / 3.33 | 26.90 / 46.00 |
| (d) fine-tunado + guardrails | 2.13 / 3.74 | 26.89 / 45.86 |

Latência medida nos primeiros 50 pedidos do teste sintético (GPU) e 10 (CPU), um de cada vez, incluindo tokenização e (no sistema d) pós-processamento e eventual nova tentativa. Em (c)/(d) o adaptador LoRA foi fundido ao modelo (merge) antes de medir.

Definições das métricas: ver `pedidojson/metricas.py` e a seção Avaliação do README.
