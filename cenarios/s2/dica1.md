**Onde olhar.** A varredura diz o lugar: o log de um dos slots. As linhas suspeitas
são JSON, uma por nota. Alguém mexeu no serviço há pouco: `git status` e
`git diff servico/` mostram o quê. E pense no que chega em cada pedido: o corpo traz
o `id_pessoa` de verdade, e o cabeçalho `X-Cliente`, desde a etapa 9, traz outra coisa.
