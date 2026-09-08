# Plano do Projeto — Bot de Ofertas do Mercado Livre

## 1. Visão do produto

Construir um bot capaz de receber links curtos gerados pelo Mercado Livre, consultar os dados do anúncio e gerar publicações prontas para grupos de WhatsApp e redes sociais.

O produto começará para uso próprio, mas será projetado desde o início para evoluir para um SaaS com vários usuários, login, assinatura mensal e isolamento completo dos dados de cada cliente.

## 2. Objetivo principal

O fluxo principal do MVP será:

```text
Usuário cola um link curto do Mercado Livre
        ↓
Bot resolve o redirecionamento
        ↓
Valida se é um anúncio de produto único
        ↓
Extrai título, imagem, preços e estoque
        ↓
Consulta o histórico do produto
        ↓
Calcula a redução de preço
        ↓
Gera a publicação pronta
```

Resultado esperado: o usuário não precisa copiar o endereço completo nem preencher manualmente os dados do produto.

## 3. Entrada padrão

O usuário deverá colar o link curto gerado pelo próprio Mercado Livre, por exemplo:

```text
https://meli.la/...
```

O bot também poderá aceitar links completos do Mercado Livre, mas o link curto será a entrada principal, porque é mais simples para o usuário final.

O bot deverá:

- seguir redirecionamentos;
- identificar o destino final;
- validar se o destino é um produto individual;
- preservar o rastreamento de afiliado;
- aplicar o código de afiliado configurado quando necessário;
- evitar duplicação de parâmetros de afiliado;
- registrar o link original e o link final publicado.

## 4. Código de afiliado

No primeiro momento haverá um único código de afiliado do Mercado Livre por configuração de usuário.

O código não deverá ficar fixo no código-fonte. Mesmo no MVP de uso próprio, a estrutura deverá permitir posteriormente que cada cliente tenha seu próprio código.

Regras previstas:

- preservar a atribuição existente no link quando ela já estiver correta;
- acrescentar ou substituir a atribuição conforme a configuração do usuário;
- nunca duplicar parâmetros;
- validar o link final antes da publicação.

Quando Shopee e Amazon forem adicionadas, a configuração deverá evoluir para códigos separados por marketplace:

```text
Mercado Livre: código/identificador próprio
Shopee: código/deeplink próprio
Amazon: Associate Tag próprio
```

## 5. Dados que o bot deve obter

Para cada produto, o sistema deverá tentar obter:

- título do produto;
- imagem principal;
- preço atual;
- preço anterior, quando disponível;
- histórico de preços capturados;
- percentual de redução;
- estoque ou disponibilidade;
- data e hora da captura;
- link original;
- link afiliado final;
- marketplace;
- status da oferta.

### Histórico de preços

O sistema deverá salvar cada consulta para permitir mensagens como:

```text
Semana passada: R$ 49,90
Hoje: R$ 37,00
Redução: 25,85%
```

O preço anterior deverá ser baseado no histórico real capturado pelo sistema, e não apenas em um valor exibido como “preço de referência” na página.

### Estoque e disponibilidade

O bot deverá diferenciar, sempre que possível:

- produto disponível;
- produto sem estoque;
- anúncio encerrado;
- página removida;
- preço alterado;
- link inválido;
- falha temporária de consulta.

Produto sem estoque ou anúncio inválido não deverá gerar publicação automaticamente.

## 6. Validação de links

Nem todo link curto do Mercado Livre representa um produto individual.

Foi testado um link que abriu uma página social/coleção do Mercado Livre, com vários produtos associados a `256ROBSON`. Embora a página apresentasse título, imagem e preços de produtos, esses dados não eram confiáveis como dados de um anúncio único.

Por isso, o bot deverá classificar o destino antes de extrair os dados:

```text
Produto individual       → continuar processamento
Página social/coleção    → pedir link de produto específico
Página inválida/removida → informar erro
Falha temporária         → permitir nova tentativa
```

Mensagem sugerida para página social:

```text
Este link abre uma página com vários produtos do Mercado Livre.
Para gerar uma oferta, envie o link curto de um produto específico.
```

## 7. Formato de publicação

O modelo-base definido é:

```text
🛍️ {título}
De R$ {preço_anterior}
💥 Por R$ {preço_atual}
📉 Antes: R$ {preço_historico} | Redução de {percentual}%
🛒 Compre aqui 👉 {link_afiliado}
⚠️ Promoção sujeita à alteração de preço e estoque do site
{hashtags}
```

Exemplo inicial fornecido:

```text
🛍️ Kit 30 Anel Para Guardanapo Argola Madeira Prendedor
De R$ 49,90
💥 Por R$ 37,00
🛒 Compre aqui 👉
⚠️ Promoção sujeita à alteração de preço e estoque do site
#publi #MercadoLivre
```

O texto deverá poder ser personalizado futuramente por usuário, campanha ou canal.

## 8. Canais de publicação

### WhatsApp

No primeiro momento, o bot não gastará com API oficial do WhatsApp nem usará automação não oficial de WhatsApp Web.

O MVP deverá gerar o texto e oferecer uma saída fácil para copiar e encaminhar manualmente aos grupos.

Automação não oficial poderá causar bloqueio do número e não será tratada como base segura do produto.

### Telegram

Será o primeiro canal recomendado para publicação automática, pois bots podem publicar em canais e grupos nos quais tenham permissão adequada.

### Facebook e Instagram

Serão adicionados posteriormente usando integrações oficiais e contas com as permissões necessárias. Instagram deverá considerar contas profissionais e os diferentes formatos de publicação.

## 9. Arquitetura planejada

O núcleo deverá ser separado dos conectores de marketplace e dos canais.

```text
Núcleo do produto
├── Autenticação e usuários
├── Ofertas
├── Histórico de preços
├── Geração de conteúdo
├── Validação de disponibilidade
├── Rastreamento de links
└── Registro de publicações

Conectores de marketplace
├── MercadoLivreAdapter
├── ShopeeAdapter (futuro)
└── AmazonAdapter (futuro)

Conectores de publicação
├── Copiar para WhatsApp
├── Telegram (futuro próximo)
├── Facebook (futuro)
└── Instagram (futuro)
```

Cada marketplace deverá implementar uma interface semelhante a:

```text
identificar_link()
resolver_link()
extrair_produto()
extrair_preco()
extrair_estoque()
extrair_imagem()
aplicar_afiliado()
validar_disponibilidade()
```

Essa separação permitirá adicionar Shopee e Amazon sem reconstruir o histórico, os templates, a autenticação ou o painel.

## 10. Evolução para SaaS

O SaaS será uma única plataforma usada por vários clientes, com banco de dados compartilhado e isolamento por login.

Cada registro relacionado a um cliente deverá possuir `user_id` ou equivalente desde o primeiro dia.

Cada usuário terá, futuramente:

- login e senha;
- código de afiliado próprio;
- histórico de produtos;
- ofertas geradas;
- publicações realizadas;
- hashtags e templates próprios;
- canais conectados;
- plano e status da assinatura;
- limites de uso.

Nenhum usuário poderá visualizar ofertas, códigos, históricos ou configurações de outro usuário.

## 11. Etapas do projeto

### Etapa 0 — Planejamento e validação

- registrar decisões do produto;
- validar links curtos e páginas sociais;
- definir campos do produto e do histórico;
- confirmar estratégia de afiliado;
- escolher a fonte de dados mais confiável para o Mercado Livre;
- definir mensagens de erro e estados da oferta.

### Etapa 1 — Núcleo do Mercado Livre

- receber link curto;
- resolver redirecionamento;
- detectar produto individual;
- extrair título, imagem, preço e disponibilidade;
- aplicar código de afiliado;
- salvar produto e primeira captura;
- gerar publicação formatada;
- impedir publicação de produtos indisponíveis.

### Etapa 2 — Histórico e qualidade da oferta

- consultar novamente produtos já registrados;
- salvar variações de preço;
- calcular redução percentual;
- mostrar data da captura;
- detectar anúncio removido ou sem estoque;
- evitar duplicação da mesma oferta;
- registrar erros e tentativas.

**Status da Fase 2:** concluída em testes automatizados. O sistema agora consulta a última captura por produto e usuário, calcula a redução real, registra indisponibilidade, evita capturas repetidas com o mesmo preço e inclui a redução na publicação quando aplicável. O teste com link real continua sendo um checkpoint operacional antes de produção.

### Etapa 3 — Interface web responsiva

- tela de login;
- tela para colar o link;
- campo de código de afiliado;
- prévia com imagem e texto;
- botão de copiar;
- histórico de ofertas;
- status de disponibilidade;
- uso confortável em celular.

**Decisões de segurança da Fase 3:**

- autenticação local com senha derivada por PBKDF2-HMAC-SHA256, salt aleatório e comparação em tempo constante;
- sessões opacas aleatórias, armazenadas no servidor somente como hash, com expiração, logout e rotação após login;
- cookies `HttpOnly`, `SameSite=Lax` e `Secure` obrigatório em produção;
- token CSRF obrigatório em todos os formulários `POST`, inclusive login;
- limitação de tentativas combinando IP e e-mail, com resposta uniforme;
- código de afiliado armazenado separadamente, acessível apenas no servidor e mascarado na interface;
- consultas de ofertas e histórico sempre filtradas por `user_id`;
- nenhuma senha, sessão, código ou URL afiliada será gravada em logs;
- o link afiliado final continuará sendo exibido apenas porque a cópia manual exige esse dado; o código não terá campo de exibição separado;
- o servidor WSGI de desenvolvimento não será exposto diretamente à internet: produção exige HTTPS, proxy/servidor WSGI adequado, headers de segurança, backup e permissões restritas no banco.

**Status da Fase 3:** base de segurança e tela inicial implementadas e testadas. A publicação real em produção permanece bloqueada até concluir a integração web do histórico, criação/recuperação de usuários, TLS, backup, migrações e configuração de cookies seguros. O link afiliado final aparece na prévia porque a cópia manual exige o destino; o código permanece separado e não é exibido novamente.

### Etapa 4 — Telegram e fluxo operacional

- conectar bot do Telegram;
- escolher canal ou grupo autorizado;
- publicar texto e imagem;
- registrar sucesso ou falha;
- oferecer aprovação manual antes do envio;
- configurar frequência e horários.

**Decisões da Fase 4:**

- o token do bot será recebido por configuração/ambiente e nunca ficará no código, banco ou logs;
- o conector Telegram ficará isolado em `bot_ofertas/publishers/telegram/`;
- geração de prévia e envio serão operações distintas: nenhuma oferta será enviada sem aprovação explícita;
- o envio preferirá `sendPhoto`, usando a imagem da oferta e o texto como legenda;
- toda tentativa será registrada com `user_id`, destino, status, data, identificador da mensagem e erro sanitizado;
- o transporte HTTP será injetável, permitindo testes sem rede e sem credenciais reais;
- grupos e canais só poderão ser usados depois de o bot receber permissão adequada no Telegram.

**Status da Fase 4:** primeiro corte concluído e testado. O conector envia imagem e texto somente após aprovação explícita, registra pendência, sucesso ou falha e sanitiza erros. Ainda falta integrar os controles à interface da Fase 3, selecionar canais autorizados e implementar agendamento; a execução com token real permanece pendente.

### Etapa 5 — Facebook e Instagram

- conexão de página do Facebook;
- conexão de conta profissional do Instagram;
- publicação de imagem e texto;
- adequação do conteúdo por formato;
- controle de permissões e falhas.

### Etapa 6 — Preparação comercial do SaaS

- cadastro de usuários;
- isolamento multiusuário;
- planos e limites;
- assinatura mensal;
- painel administrativo;
- logs e métricas;
- recuperação de senha;
- proteção de credenciais e códigos afiliados.

### Etapa 7 — Novos marketplaces

- adicionar Shopee como novo adaptador;
- adicionar Amazon como novo adaptador;
- criar códigos de afiliado separados por marketplace;
- adaptar regras de preço e estoque de cada fonte;
- manter o mesmo painel e histórico central.

## 12. Critério do primeiro MVP pronto

O primeiro MVP será considerado funcional quando for possível:

1. colar um link curto de produto do Mercado Livre;
2. identificar corretamente o anúncio;
3. obter título, imagem, preço e disponibilidade;
4. aplicar o código de afiliado;
5. salvar a captura;
6. gerar uma publicação pronta para copiar;
7. recusar corretamente links de página social, produto sem estoque ou anúncio inválido.

## 13. Decisões já tomadas

- começar somente com Mercado Livre;
- usar links curtos como entrada principal;
- manter o código de afiliado configurável;
- guardar histórico de preços;
- mostrar redução de preço quando houver histórico confiável;
- considerar imagem um dado obrigatório para publicação;
- não publicar produto sem estoque;
- não investir inicialmente em API oficial do WhatsApp;
- usar WhatsApp inicialmente por cópia manual;
- preparar Telegram, Facebook e Instagram como conectores futuros;
- preparar a estrutura para Shopee e Amazon;
- evoluir para um SaaS com assinatura mensal;
- manter isolamento de dados por login;
- não executar automações destrutivas ou publicar sem aprovação até o fluxo estar validado.

## 14. Pontos ainda em aberto

- fonte técnica final para consulta dos dados do Mercado Livre: API oficial, metadados públicos ou outra solução compatível;
- método exato para preservar ou aplicar a atribuição de afiliado em links curtos;
- tecnologia final do backend, frontend e banco de produção;
- necessidade de aprovação manual ou publicação automática no primeiro uso;
- modelo de planos e preços do SaaS;
- periodicidade de atualização de estoque e preço;
- política de retenção do histórico;
- identidade visual e nome comercial do produto.

## 15. Implementação da Fase 1

### Decisão arquitetural

O bot será criado como uma aplicação independente em `bot_ofertas/`, sem dependência do projeto `graphify/`. Os domínios ficarão em pastas separadas para que novos marketplaces e canais possam ser adicionados sem alterar o núcleo.

```text
bot_ofertas/
├── core/                         # modelos, contratos e orquestração
├── marketplaces/mercado_livre/  # resolução, extração e afiliado
├── publishers/manual/            # publicação para copiar e encaminhar
└── storage/                      # persistência SQLite
tests/phase1/                    # testes sem dependência de rede
```

Decisões do piloto:

- Python com biblioteca padrão, reduzindo dependências na primeira validação;
- SQLite para salvar produto, captura e `user_id` desde o início;
- dependências de rede, relógio e persistência injetáveis para testes determinísticos;
- extração baseada em URL canônica, metadados da página e JSON-LD, sem assumir que título, preço e imagem bastam para identificar um produto;
- estados explícitos para link inválido, página não-produto, indisponibilidade, imagem ausente, falha temporária e erro de extração;
- código de afiliado lido de configuração TOML, sem valor fixo no código-fonte;
- ausência de histórico não inventa preço anterior nem percentual de redução;
- produto sem estoque ou sem imagem não gera publicação.

### Critério de conclusão da Fase 1

A fase estará concluída quando os testes demonstrarem o fluxo completo com HTML simulado: receber e resolver o link, validar produto individual, extrair os dados, aplicar afiliado, salvar a primeira captura, gerar publicação e recusar entradas inválidas ou indisponíveis. Depois disso, o fluxo será testado manualmente com um link real antes de iniciar a Fase 2.

**Status:** implementação automatizada concluída. Os testes da Fase 1 cobrem o fluxo completo, link não-produto, produto sem estoque e substituição de afiliado sem duplicação. O teste manual com link real permanece como validação operacional antes da Fase 2.

## 16. Cadastro, perfis e segurança de acesso

### Regra de negócio proposta

O cadastro será obrigatório para qualquer usuário e exigirá:

- nome completo;
- CPF;
- e-mail;
- data inicial de liberação;
- data final de liberação;
- tipo de conta/perfil;
- senha ou convite para criação da senha.

Somente os perfis `cliente` e `Administrador` existirão. O Administrador será o único perfil autorizado a cadastrar usuários, liberar acessos, alterar validade, suspender contas e cuidar do painel financeiro. Não haverá perfil `Master` nem `Owner` separado.

O sistema poderá ter mais de um usuário Administrador somente se essa regra for aprovada futuramente; em qualquer caso, apenas o perfil Administrador terá as permissões administrativas e financeiras.

### Modelo de dados inicial

O banco deverá separar identidade, credenciais, permissões e dados sensíveis:

```text
users
├── id
├── workspace_id
├── name
├── email_normalized
├── cpf_encrypted
├── cpf_hash
├── account_type              # CLIENT ou ADMINISTRATOR
├── status                    # ACTIVE, SUSPENDED ou REVOKED
├── access_valid_from
├── access_valid_until
├── created_at
├── updated_at
└── revoked_at

user_credentials
├── user_id
├── password_salt
├── password_hash
└── password_changed_at

user_permissions
├── user_id
├── permission
├── granted_by
├── granted_at
└── revoked_at

invitations
├── id
├── workspace_id
├── email_normalized
├── invited_by
├── token_hash
├── expires_at
└── accepted_at

audit_events
├── id
├── workspace_id
├── actor_user_id
├── subject_user_id
├── action
├── result
├── occurred_at
└── metadata_json
```

O código de afiliado continuará separado em uma tabela de segredo relacionada ao usuário. O CPF deverá ser normalizado, validado, armazenado cifrado e acompanhado de hash determinístico para garantir unicidade global. CPF, senha, token, código afiliado e URLs com afiliado não poderão aparecer em logs.

### Validação do CPF

Antes de salvar o cadastro, o sistema deverá:

1. remover pontuação e espaços;
2. exigir exatamente 11 dígitos;
3. rejeitar sequências repetidas, como `00000000000`;
4. calcular e conferir os dois dígitos verificadores;
5. verificar unicidade global pelo hash do CPF normalizado;

A validação matemática impede CPFs com formato ou dígitos incorretos, rejeita sequências repetidas e aceita entradas formatadas com pontuação. O algoritmo dos dois dígitos verificadores foi incorporado à implementação oficial em `bot_ofertas/identity/cpf.py`. O sistema usará exclusivamente essa validação local.

### Validade obrigatória

O acesso somente será permitido quando:

```text
status = ACTIVE
AND access_valid_from <= agora_utc
AND agora_utc < access_valid_until
```

Regras:

- as duas datas são obrigatórias;
- a data final deve ser posterior à data inicial;
- o formulário usará calendário e não aceitará campo vazio;
- datas serão armazenadas em UTC;
- conta vencida não poderá fazer login nem usar rotas protegidas;
- suspensão, revogação ou redução da validade deverá invalidar sessões ativas;
- convite terá validade própria e não substituirá a validade da conta;
- toda alteração de perfil, privilégio, validade ou status será auditada.

### Autorizações

| Perfil | Permissões principais |
|---|---|
| Cliente | Usar o bot e consultar apenas seus próprios dados |
| Administrador | Cadastrar usuários, gerenciar validade, auditoria e painel financeiro |

Nenhum usuário poderá consultar dados apenas por informar um `user_id`. Toda consulta deverá aplicar `workspace_id` e o escopo autorizado no servidor.

### Regras obrigatórias do banco

- chaves estrangeiras ativas;
- `UNIQUE` para e-mail normalizado;
- `UNIQUE` para CPF hash conforme a política da organização;
- `CHECK` para perfil e status;
- `CHECK (access_valid_until > access_valid_from)`;
- índices para workspace, usuário, status e validade;
- transação única para convite, cadastro e concessão de permissão;
- suspensão e revogação lógica, preservando histórico e auditoria;
- migrações versionadas antes de alterar o banco usado em produção.

### Ordem de desenvolvimento do cadastro

1. Confirmar a política de criação de outros Administradores.
2. Criar migração do banco para usuários, credenciais, validade e permissões.
3. Criar cadastro administrativo com validação de CPF, e-mail e datas.
4. Criar convite emitido somente pelo Administrador.
5. Criar ativação de usuário e definição de senha.
6. Aplicar validade e autorização em todas as rotas.
7. Criar auditoria de acessos e alterações administrativas.
8. Liberar painel financeiro somente para o Administrador.
9. Testar isolamento, vencimento, suspensão, convite e tentativa de acesso ao financeiro.

**Status:** perfis e regra de CPF confirmados. O cadastro administrativo já possui serviço transacional, validação local e proteção criptográfica do CPF. A validação ficará limitada ao formato e aos dígitos verificadores.

## 17. Migração segura do banco

Foi criada a migração versionada `v1` em `bot_ofertas/storage/migrations.py`. Ela é aplicada automaticamente ao abrir o `AuthStore` e possui as seguintes garantias:

- `PRAGMA foreign_keys = ON` em cada conexão;
- execução transacional com `BEGIN IMMEDIATE`, `COMMIT` e `ROLLBACK` em caso de erro;
- controle de versão por `PRAGMA user_version`;
- criação aditiva de `user_profiles` e `audit_events`, sem apagar as tabelas legadas;
- perfis limitados a `CLIENT` e `ADMINISTRATOR`;
- status limitados a `ACTIVE`, `SUSPENDED` e `REVOKED`;
- datas inicial e final obrigatórias, com data final posterior à inicial;
- CPF hash único globalmente e campo separado para CPF cifrado;
- e-mail normalizado único dentro dos perfis;
- chaves estrangeiras e índices para acesso e auditoria;
- migração idempotente, sem reaplicar alterações já concluídas.

A migração não preenche CPF cifrado com dados falsos e não implementa criptografia própria. O cadastro usa AES-GCM por meio da biblioteca auditada `cryptography`, com chaves fornecidas externamente ao processo. A validação dos dígitos existe em `bot_ofertas/identity/cpf.py` e não haverá consulta externa de CPF.

**Status:** migração v1 implementada e integrada ao AuthStore. Cadastro administrativo inicial implementado com criptografia de CPF, validação de perfil/período, transação atômica e auditoria. Convite, auditoria ampliada e painel financeiro continuam como próximas entregas.

