**Onde olhar.** Três fontes, e cada uma sabe uma parte. A produção sabe o que
responde (`make producao` e `/modelo`). O MLflow sabe para onde cada alias aponta
agora, e as tags da versão contam por onde ela passou (o portão grava `portao` e
`portao_motivos`). A trilha (`make auditoria`) sabe quem mudou cada alias, quando
e por quê, mas só do que passou pelos comandos da jornada. Repare no que o MLflow
não guarda: quem mudou o alias.
