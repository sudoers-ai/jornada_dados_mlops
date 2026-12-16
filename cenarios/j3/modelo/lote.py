"""
O lote noturno: pontua de uma vez os pedidos do dia, sem rede e sem MLflow.
(Aqui, os pedidos de exemplo da imagem de producao.)
"""
import json
from pathlib import Path

from liga.contrato import Entrada, quadro
from servico.app import META, pontuar

exemplo = json.loads(Path("servico/exemplo.json").read_text(encoding="utf-8"))
notas = pontuar(quadro(Entrada(**exemplo)))
print(json.dumps({"versao": META["versao"], "pedidos": len(notas),
                  "revisar": int(sum(n >= META["threshold"] for n in notas)),
                  "probabilidades": [float(n) for n in notas]}))
