# dash_leia
Dashboard Leia

## Fotos

Módulo para gerenciar uma biblioteca de fotos local: envie fotos, analise
automaticamente quais estão desfocadas ou duplicadas, revise o resultado e
escolha o que apagar (a exclusão sempre pede confirmação antes de executar).

- **Desfoque**: calculado pela variância do Laplaciano (heurística clássica de
  nitidez) — fotos abaixo do limite configurado são marcadas como desfocadas.
- **Duplicadas**: calculado por hash perceptual (dHash); fotos com hashes
  muito próximos são agrupadas, e a mais nítida do grupo é sugerida para
  manter, as demais para excluir.

### Como rodar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Depois acesse http://localhost:8000

### Testes

```bash
source .venv/bin/activate
pytest
```
