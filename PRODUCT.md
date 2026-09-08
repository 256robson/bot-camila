# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Python WSGI com HTML, CSS e JavaScript; o projeto possui backend autenticado e uma interface demonstrativa estatica.

## Users

O usuario inicial e Robson, operador de ofertas. Ele cola links de marketplaces para validar produtos, encontrar reducoes de preco, gerar publicacoes atrativas e encaminha-las para grupos ou canais. No futuro, clientes afiliados do Mercado Livre, Shopee e Amazon tambem usarao o sistema para gerar renda com divulgacao.

## Product Purpose

O produto transforma links de produtos em ofertas validadas e prontas para divulgacao. Resolve o link, confirma que ele representa um produto individual, coleta dados atuais, consulta historico de precos, calcula a reducao e gera um texto publicavel. Sucesso significa reduzir o trabalho manual e ajudar o operador ou afiliado a divulgar ofertas que sejam claras, atrativas e baseadas em dados reais.

## Positioning

O diferencial nao e apenas consultar precos, pois os marketplaces ja fazem isso. O produto transforma dados de produtos em comunicacao de oferta pronta para vender, combinando validacao de anuncio, historico real de preco, aplicacao correta de afiliado e distribuicao para canais de divulgacao.

## Operating Context

O fluxo principal e colar um link curto ou completo, validar o destino, extrair os dados do produto, revisar a publicacao e encaminha-la. O uso inicial e proprio e local, em ambiente nao exposto diretamente a internet. WhatsApp sera atendido inicialmente por copia e encaminhamento manual; Telegram e o primeiro canal previsto para publicacao automatica.

## Capabilities and Constraints

- Aceitar links curtos e completos dos marketplaces.
- Identificar e validar produto individual antes de extrair dados.
- Diferenciar produto disponivel, sem estoque, anuncio encerrado, pagina removida, preco alterado, link invalido e falha temporaria quando possivel.
- Registrar historico real de precos capturados e calcular reducoes.
- Gerar texto de oferta com titulo, precos, reducao, link afiliado, aviso de estoque/preco e hashtags.
- Proteger o codigo de afiliado por usuario e evitar duplicacao de parametros.
- Comecar com Mercado Livre e evoluir para Shopee e Amazon, com identificadores de afiliado separados por marketplace.
- Nao usar API oficial do WhatsApp nem automacao nao oficial do WhatsApp Web como base do produto.
- Telegram requer permissoes adequadas no canal ou grupo.
- Dados de autenticacao e CPFs devem permanecer protegidos e isolados por usuario.
- O codigo de afiliado nao deve ficar fixo no codigo-fonte.
- Paginas sociais ou colecoes nao devem ser tratadas como anuncios individuais.
- A interface autenticada do backend e distinta da tela demonstrativa estatica existente.

## Brand Commitments

**Regra de nome:** o nome oficial e unico deste SaaS e **Kopi**. Interfaces, documentacao, rotas administrativas, mensagens e futuras integracoes devem usar Kopi como nome do produto. Ofertaria fica apenas como referencia historica da interface anterior e nao deve ser usado como marca ativa.

O produto deve comunicar controle operacional, clareza financeira e confianca sem inventar dados, provas ou promessas de venda. Numeros exibidos em prototipos e telas demonstrativas sao ficticios e servem exclusivamente para visualizar graficos, tabelas e estados da interface.

## Evidence on Hand

- Plano do produto em `PLANO-PROJETO-BOT-MERCADO-LIVRE.md`.
- Procedimentos e limites do ambiente local em `LOCAL-TESTE.md`.
- Implementacao do backend web em `bot_ofertas/web/app.py`.
- Interface demonstrativa em `bot_ofertas/web/static/index.html`, `styles.css` e `app.js`.
- Persistencia local em `bot_ofertas.local.sqlite3`.
- Nao ha depoimentos, clientes, metricas de conversao ou outros comprovantes comerciais confirmados; futuras interfaces nao devem fabrica-los.

## Product Principles

- Transformar dados em divulgacao acionavel.
- Priorizar historico real e disponibilidade verificavel.
- Tornar a revisao humana clara antes da publicacao.
- Preservar atribuicao de afiliado sem duplicidade ou perda de rastreamento.
- Evoluir de uso proprio para clientes com isolamento e configuracao por usuario.

## Accessibility & Inclusion

Nenhum padrao especifico foi confirmado alem dos requisitos gerais de acessibilidade para uma interface web utilizavel, com formularios compreensiveis, estados de erro claros e controles operaveis.
