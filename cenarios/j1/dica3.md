**Como resolver.** Faça o deploy da versão do `@champion`:

    make deploy v=N        (troque o N pelo número da versão do @champion, que o MLflow mostra)

O deploy azul/verde sobe a versão no slot livre, espera ficar saudável e só então
vira o tráfego. O slot antigo continua ligado, pronto para um rollback. Depois:
`make conferir c=j1`.
