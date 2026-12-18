**Como resolver.** Em vez de ignorar a coluna, dê a ela um limite próprio, acima do
que o calendário explica e abaixo do que a "Volta, cliente!" fez. Por exemplo, no
`treino/vigia.yaml`, um bloco novo (`limites:`, com a coluna e o limite dela), fora do
`ignorar`, e no `avisos()` do `treino/vigia.py` cada coluna usa o próprio limite, se
tiver um, e o `psi_maximo` se não tiver.

O `decidir()` não muda: quem manda agir continua sendo a fila, e a coluna que mudou
vira aviso. Também não suba o `psi_maximo` de todo mundo: a promoção da etapa 8 deixaria
de ser avisada. Depois: `make vigiar` (o aviso aparece, nada a fazer), e
`make conferir c=p3`.
