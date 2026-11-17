# Métricas — PedidoJSON PT-BR

Gerado automaticamente por `avaliar.py` em 2026-11-16 11:08. Não edite à mão.

- Modelo base: `Qwen/Qwen2.5-1.5B-Instruct`; adaptador: `outputs/mvp` (70.5 MB)
- Hardware: GPU NVIDIA GeForce RTX 3060; CPU Intel64 Family 6 Model 183 Stepping 1, GenuineIntel (14 threads)
- Decodificação gulosa (greedy), repetition_penalty=1.0, max_new_tokens=512

## Teste sintético (cardápios não vistos no treino) (n = 100)

| Sistema | JSON válido | Schema ok | Acerto exato | Item P | Item R | Item F1 | Produto alucinado | Recall não-encontrados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| (a) base zero-shot | 96.0% | 13.0% | **0.0%** | 9.3% | 2.0% | 3.3% | 38.9% | 3.3% |
| (b) base few-shot (3 ex.) | 100.0% | 91.0% | **25.0%** | 51.9% | 53.8% | 52.9% | 8.9% | 10.0% |
| (c) fine-tunado (LoRA) | 100.0% | 100.0% | **41.0%** | 76.0% | 78.7% | 77.3% | 1.9% | 16.7% |
| (d) fine-tunado + guardrails | 100.0% | 100.0% | **43.0%** | 77.5% | 78.7% | 78.1% | 0.0% | 33.3% |

Guardrails: (d) fine-tunado + guardrails: retentativas 0.0%, fallback vazio 0.0%.

Itens no ouro: 249; termos em `nao_encontrados` no ouro: 30.

## Latência por pedido (segundos, média / p95, batch = 1)

| Sistema | GPU | CPU |
|---|---:|---:|
| (a) base zero-shot | 2.11 / 3.68 | 22.37 / 31.63 |
| (b) base few-shot (3 ex.) | 2.79 / 4.39 | 35.89 / 39.74 |
| (c) fine-tunado (LoRA) | 2.26 / 3.14 | 25.10 / 29.38 |
| (d) fine-tunado + guardrails | 2.16 / 3.19 | 24.95 / 29.18 |

Latência medida nos primeiros 20 pedidos do teste sintético (GPU) e 3 (CPU), um de cada vez, incluindo tokenização e (no sistema d) pós-processamento e eventual nova tentativa. Em (c)/(d) o adaptador LoRA foi fundido ao modelo (merge) antes de medir.

Definições das métricas: ver `pedidojson/metricas.py` e a seção Avaliação do README.
