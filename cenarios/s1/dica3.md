**Como resolver.** Na ordem:

1. Registre o que estava no ar: `make assumir alias=champion motivo="troca por fora, versão N, barrada pelo portão; será desfeita"`
2. Desfaça: `make rollback`. Depois, no MLflow, aponte o `@anterior` de volta para a
   versão de antes e assuma: `make assumir alias=anterior motivo="..."`
3. No `producao/deploy.sh`, antes do passo 1, pergunte à trilha:

       docker compose exec -T jupyter python -W ignore -m governanca.liberar "$versao" || exit 1

   e escreva o `governanca/liberar.py`. Com `divergencias()` e `trilha()`, de
   `liga/auditoria.py`, ele termina com erro (`sys.exit(1)`) se a trilha não explica
   os aliases de agora, ou se a versão não é o `@champion` nem o `@anterior` que ela
   explica.
4. O slot sem tráfego ainda roda a versão barrada: o `make ensaio` (etapa 5) põe o
   `@anterior` nele, com o seu deploy novo, e volta o tráfego para o campeão.

Depois: `make auditoria`, `make model-card` (o `@champion` mudou) e `make conferir c=s1`.
