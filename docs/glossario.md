# 📖 Glossário

> ⬅️ [README principal](../README.md)

| Termo | O que é |
|---|---|
| **Alerta (regra de)** | Uma expressão PromQL com um `for`: verdadeira por mais tempo que o `for`, o alerta dispara. Aqui, em `observabilidade/alertas.yml`. |
| **Alias** | Apelido de uma versão no Model Registry (`@champion`, `@challenger`, `@candidato`). Pode ser movido de uma versão para outra. |
| **@anterior** | O alias do campeão que saiu na última promoção: é para ele que se volta se a versão nova der problema. |
| **Artefato imutável** | O que vai para produção e nunca muda depois de montado: aqui, a imagem `antifraude:vN`. Mudou algo? É outra imagem. |
| **Azul/verde (blue/green)** | Dois lugares para a imagem e um proxy na frente: a versão nova sobe no lugar livre e o tráfego só muda quando ela está pronta. |
| **Bootstrap** | Refazer a conta milhares de vezes sorteando, com reposição, a unidade do experimento. A faixa do meio dos resultados é o intervalo de confiança. |
| **Cadeia de suprimentos** | Tudo o que entra na imagem sem ser escrito por você: as bibliotecas, a imagem base, o modelo. Cada elo é uma porta de entrada. |
| **Camada** | Cada instrução do Dockerfile gera uma camada. O Docker reaproveita (cache) as camadas que não mudaram: por isso o que muda pouco vem primeiro. |
| **Canary** | Uma fração pequena dos clientes atendida pela versão nova, de verdade. Se der problema, poucos sentem. |
| **CD (entrega contínua)** | O passo seguinte ao CI: a versão aprovada vai para o ar sem trabalho manual. Fica para a etapa 5. |
| **Chargeback** | A devolução do dinheiro ao dono do cartão numa compra fraudulenta. Quem paga é a loja. |
| **CI (integração contínua)** | A cada mudança, uma máquina refaz tudo do zero e roda os testes. Aqui, o `make ci`, que o GitHub Actions também roda. |
| **Concept drift** | A relação entre os dados e a resposta mudou: o mesmo pedido, que antes era seguro, agora é fraude. Só os rótulos mostram. |
| **Contador** | Uma medida que só cresce (pedidos pontuados). O que interessa é o quanto ela cresceu por segundo: o `rate`. |
| **Contexto de build** | A pasta que o `docker build` envia para montar a imagem. O `.dockerignore` decide o que entra. |
| **Contrato de entrada** | O que a API aceita: campos, tipos e limites (`liga/contrato.py`). Pedido fora do contrato volta com 422. |
| **Data drift** | Os dados que chegam mudaram em relação aos do treino (aqui, medido pelo PSI). Pode mudar a fila sem mudar a fraude. |
| **Dockerfile** | A receita da imagem, instrução por instrução. |
| **Fixture** | Uma peça que o pytest monta e entrega ao teste que a pede como argumento (`modelo`, `cliente`). Fica em `testes/conftest.py`. |
| **Gatilho (de retreino)** | O que o vigia dispara quando as regras mandam agir: treinar, passar no portão e promover, sem pular nenhum passo. |
| **Grafana** | O painel: consulta o Prometheus e desenha os gráficos. Aqui, na porta 3100. |
| **HEALTHCHECK** | O comando que o Docker repete para saber se o container está saudável (`healthy`), e não só ligado. |
| **Histograma** | Uma medida que conta quantas observações caíram em cada faixa (`_bucket`). Dele saem a média e o p95. |
| **HMAC** | Um hash com segredo. Sem o segredo, não dá para recalcular: é o que impede de achar o cliente testando todos os ids. |
| **Imagem** | O pacote com o sistema, as bibliotecas, o código e (aqui) o modelo. Um container é uma imagem rodando. |
| **Impressão digital** | O sha256 de algo que decide o modelo (dados, código, receita). Mudou um byte, mudou a impressão. Vai como tag do run. |
| **Intervalo de confiança** | A faixa onde a diferença verdadeira provavelmente está. Se ela pega o zero, não dá para dizer quem é melhor. |
| **Latência p95** | O tempo dentro do qual ficam 95% das respostas. A média esconde os pedidos lentos; o p95, não. |
| **LGPD** | A Lei Geral de Proteção de Dados (Lei 13.709/2018): finalidade, necessidade, base legal, retenção e os direitos do titular, como pedir revisão de decisão automatizada (art. 20). |
| **Linhagem** | O caminho de ida e volta entre o que está no ar e de onde veio: imagem → versão do modelo → run → dados e código. |
| **Lock (de dependências)** | A lista com a versão E o sha256 de cada pacote. Com `pip install --require-hashes`, um arquivo diferente do esperado não entra. |
| **Métricas de entrega** | Frequência de deploy, tempo até a produção, mudanças que falham e tempo de recuperação. Vieram das equipes de software (as métricas DORA) e valem para o modelo. |
| **Model card** | A ficha de um modelo: para que serve, como decide, com que dados, quão bem, de onde veio e o que não sabe. Aqui, gerado do registry pelo `make model-card`. |
| **Model Registry** | A parte do MLflow que guarda as versões de um modelo e os aliases. É onde o modelo é escolhido. |
| **Mutante** | Um defeito plantado de propósito numa cópia do código. Se algum teste falha, o mutante morreu; se todos passam, o teste não protege aquela regra. |
| **Pickle** | O formato de serialização do Python. Guarda instruções de como remontar o objeto, e uma delas pode ser rodar um comando: carregar pickle de fora é rodar código de fora. |
| **Portão (de promoção)** | A decisão automática que deixa ou não um `@candidato` virar `@champion`, com regras escritas em `treino/portao.yaml`. |
| **Premissa** | Um número do negócio que a conta usa e que o time de dados não inventa, como o custo de uma revisão. Toda premissa tem fonte. |
| **Prometheus** | O serviço que, de tempos em tempos, lê o `/metrics` de cada alvo, guarda os números com a hora e avalia as regras de alerta. |
| **PromQL** | A linguagem de consulta do Prometheus. `rate(x[1m])`: quanto o contador `x` cresceu por segundo no último minuto. |
| **Proxy** | Quem recebe os pedidos e repassa para um dos slots. Aqui, um nginx na porta 8200. |
| **Pseudônimo** | Um código no lugar do identificador, estável para o mesmo cliente. Com HMAC e um segredo, só quem tem o segredo volta ao cliente. |
| **PSI** | Population Stability Index: o quanto a distribuição de uma coluna mudou. Até 0,10, estável; acima de 0,25, mudou. |
| **pytest** | A ferramenta que acha as funções `test_...` e roda uma por uma. |
| **Recalibração** | O mesmo modelo, com outro threshold. Sem rótulos novos, é o que dá para ajustar: a fila volta ao tamanho da equipe. |
| **Receita** | O arquivo `treino/params.yaml`: a família do modelo, os hiperparâmetros, a semente, os dados e a fila. |
| **Reprodutível** | Treinado de novo com os mesmos dados, código, receita e bibliotecas, dá as mesmas notas. |
| **Retenção** | Por quanto tempo um dado pessoal fica guardado. Passou do prazo, apaga. |
| **Rollback** | Voltar para a versão anterior. No azul/verde, é virar o proxy de volta: o slot antigo continua ligado. |
| **Rótulo (LABEL)** | Uma anotação dentro da imagem (`liga.modelo.versao=1`). `docker image inspect` mostra. |
| **ruff** | Lê o código sem rodar e aponta erros: nome que não existe, import que sobra. |
| **Saldo** | O que o modelo evita de perda, menos o que custa revisar e reter cliente honesto. Sem modelo, o saldo é zero. |
| **Semente** | O número que fixa o sorteio (`random_state`). Sem ela, cada treino sorteia diferente. |
| **sha256** | A impressão digital de um arquivo. Um byte diferente, outra impressão. |
| **skops** | O formato em que o MLflow guarda o modelo. Diferente do pickle, só monta os tipos declarados confiáveis. |
| **Slot** | Um dos dois lugares da produção azul/verde: `mlops_azul` ou `mlops_verde`. |
| **Sombra (shadow)** | A versão nova recebe uma cópia de cada pedido e dá a nota, mas a resposta vai para ninguém. |
| **Tag da imagem** | O nome depois dos dois pontos (`:v1`). Aqui ela leva a versão do modelo; `:latest` não diz nada. |
| **Teste A/B** | Dois grupos, cada um atendido por uma versão, e a comparação do resultado. O sorteio dos grupos é pela unidade que importa (aqui, o cliente). |
| **Teste de comportamento** | O que o modelo tem que fazer seja qual for o algoritmo: a mesma nota com outro número de pedido, nota maior para a compra suspeita. |
| **Teste de qualidade** | Um piso de métrica (AP) no conjunto de teste: abaixo dele, a versão não segue. |
| **Trilha de auditoria** | O registro de quem fez o quê, quando e por quê. Aqui, a tabela `governanca.trilha`, que só aceita INSERT. |
| **USER** | Com que usuário o container roda. Sem a instrução, é root. |
| **Vigia** | O job que olha a semana que chegou e decide, com as regras de `treino/vigia.yaml`, se é para agir. Cada vigia vira um run no MLflow. |
| **Workflow** | O arquivo em `.github/workflows/` que diz ao GitHub Actions quando rodar (push, pull request) e o quê. |
