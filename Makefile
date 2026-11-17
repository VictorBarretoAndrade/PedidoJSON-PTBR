PY ?= python

.PHONY: dados treino avaliacao readme hf app testes validar-real mvp

dados:
	$(PY) gerar_dados.py

treino:
	$(PY) treinar.py --limitar-vram-gb 8

avaliacao:
	$(PY) avaliar.py --adaptador outputs/adaptador --saida results
	$(PY) atualizar_readme.py

readme:
	$(PY) atualizar_readme.py

# monta hf/ (modelo, dataset, Space) sem publicar. Ex.: make hf HF_USER=meu_usuario
hf:
	$(PY) preparar_hf.py --usuario $(HF_USER)

app:
	$(PY) app.py

testes:
	$(PY) -m pytest -q

validar-real:
	$(PY) validar_teste_real.py

# MVP: poucos dados, 1 época, avaliação em 100 pedidos
mvp:
	$(PY) gerar_dados.py
	$(PY) treinar.py --epocas 1 --limite-treino 600 --limite-val 100 --eval-steps 10 --saida outputs/mvp --resultados results/mvp --limitar-vram-gb 8
	$(PY) avaliar.py --adaptador outputs/mvp --limite-sintetico 100 --latencia-gpu 20 --latencia-cpu 3 --saida results/mvp
