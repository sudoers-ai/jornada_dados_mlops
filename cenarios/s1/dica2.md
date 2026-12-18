**O que está errado.** Alguém apontou o `@champion` para uma versão que o portão
barrou (ou que nem passou por ele), direto no MLflow, e subiu essa versão no slot livre. Nada passou pelos
comandos da jornada, por isso a trilha não sabe. Uma versão barrada não se assume:
desfaça. O `make rollback` volta o tráfego e o registry, e anota na trilha, mas
repare no que ele deixa para trás: o `@anterior` passa a ser a versão barrada, e o
slot sem tráfego continua com ela. O próximo rollback a poria de volta no ar.

A porta aberta é o `producao/deploy.sh`: ele vira o tráfego para qualquer versão
que tenha imagem, sem perguntar nada à trilha.
