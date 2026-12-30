"""Injeta no README.pt-BR.md os números que saíram das execuções (nada é digitado à mão).

Fontes:
  results/metricas.md      -> bloco METRICAS
  results/treino_info.json -> bloco TREINO
  data/estatisticas.json   -> bloco DADOS

Uso: python atualizar_readme.py [--readme README.pt-BR.md] [--resultados results]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def bloco_metricas(res: Path) -> str:
    md = (res / "metricas.md").read_text(encoding="utf-8")
    corpo = md[md.index("\n## ") + 1:] if "\n## " in md else md
    cab = [l for l in md.splitlines() if l.startswith("- ")]
    corpo = re.sub(r"^## ", "### ", corpo, flags=re.M)
    return "\n".join(cab) + "\n\n" + corpo.strip()


def bloco_treino(res: Path) -> str:
    i = json.loads((res / "treino_info.json").read_text(encoding="utf-8"))
    linhas = [
        "| Item | Valor |",
        "|---|---|",
        f"| Modelo base | `{i['modelo_base']}` |",
        f"| Exemplos de treino | {i['exemplos_treino']} |",
        f"| Épocas / passos | {i['epocas']} / {i['passos']} |",
        f"| Batch efetivo | {i['batch_efetivo']} ({i['batch']} × acumulação {i['grad_accum']}) |",
        f"| Learning rate | {i['lr']} (cosseno, warmup 5%) |",
        f"| LoRA | r={i['lora_r']}, alpha={i['lora_alpha']}, dropout={i['lora_dropout']}, módulos: {i['target_modules']} |",
        f"| Precisão | {i['precisao']}, gradient checkpointing |",
        f"| Comprimento | média {i['tokens_por_exemplo_media']:.0f} tokens, máx. {i['tokens_por_exemplo_max']} (limite {i['max_length']}, nada truncado) |",
        f"| Tempo de treino | {i['tempo_treino_s'] / 60:.1f} min ({i['gpu']}) |",
        f"| VRAM (pico) | {i['vram_pico_reservada_gb']} GB reservada / {i['vram_pico_alocada_gb']} GB alocada, com o processo limitado a {i['limite_vram_gb']} GB |",
        f"| Loss de validação final | {i['eval_loss_final']:.4f} |",
        f"| Tamanho do adaptador | {i['tamanho_adaptador_mb']} MB |",
        f"| Seed | {i['seed']} |",
        f"| Versões | torch {i['versoes']['torch']}, transformers {i['versoes']['transformers']}, peft {i['versoes']['peft']}, trl {i['versoes']['trl']}, Python {i['versoes']['python']} |",
    ]
    return "\n".join(linhas)


def bloco_dados(est: Path) -> str:
    e = json.loads(est.read_text(encoding="utf-8"))
    linhas = [
        "| Split | Pedidos | Cardápios | Itens | Com item fora do cardápio | Com termo ambíguo | Tamanho omitido | Com erro de digitação | Produtos nunca vistos no treino |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s, nome in (("treino", "treino"), ("validacao", "validação"), ("teste", "teste")):
        d = e[s]
        f = d["flags"]
        novos = f"{d['produtos_nunca_vistos_no_treino']} de {d['produtos_distintos']}" if "produtos_distintos" in d else "—"
        linhas.append(
            f"| {nome} | {d['exemplos']} | {d['cardapios']} | {d['itens']} | {f.get('tem_fora', 0)} | {f.get('tem_ambiguo', 0)} | "
            f"{f.get('tem_tamanho_omitido', 0)} | {f.get('tem_typo', 0)} | {novos} |"
        )
    return "\n".join(linhas)


def substituir(texto: str, nome: str, conteudo: str) -> str:
    padrao = re.compile(rf"(<!-- {nome}:INICIO -->)(.*?)(<!-- {nome}:FIM -->)", re.S)
    if not padrao.search(texto):
        raise SystemExit(f"marcador {nome} não encontrado no README")
    return padrao.sub(lambda m: f"{m.group(1)}\n{conteudo}\n{m.group(3)}", texto)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--readme", default="README.pt-BR.md")
    ap.add_argument("--resultados", default="results")
    ap.add_argument("--estatisticas", default="data/estatisticas.json")
    args = ap.parse_args()
    p = Path(args.readme)
    t = p.read_text(encoding="utf-8")
    t = substituir(t, "METRICAS", bloco_metricas(Path(args.resultados)))
    t = substituir(t, "TREINO", bloco_treino(Path(args.resultados)))
    t = substituir(t, "DADOS", bloco_dados(Path(args.estatisticas)))
    p.write_text(t, encoding="utf-8")
    print(f"{p} atualizado.")


if __name__ == "__main__":
    main()
