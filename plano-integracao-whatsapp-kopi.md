# Documento de Arquitetura e Plano de Implementação: Módulo WhatsApp (KOPI Ofertas)

Este documento estabelece o plano técnico em três fases para a implementação, validação e escala do sistema de autenticação via QR Code e espelhamento de mensagens para o **KOPI Ofertas**, utilizando gateway de mensageria independente (Evolution API), Node.js, PostgreSQL e Redis.

---

## Fase 1: Infraestrutura Base, Instância e Geração do QR Code

### 1. Objetivo da Fase
Estabelecer o ambiente de backend/container para o gateway de mensageria, criar a rota de provisionamento de instâncias e garantir a renderização segura do QR Code de autenticação no frontend (React/Vite).

### 2. Escopo Técnico e Arquitetura
* **Containerização do Gateway:** Implantação da Evolution API (ou equivalente) via Docker, conectada a um banco de dados relacional (PostgreSQL) para isolamento dos dados de sessão de cada usuário.
* **Endpoint de Criação de Instância (`/instance/create`):** O backend do KOPI consome a API do gateway para registrar uma nova instância vinculada ao ID do usuário autenticado no SaaS.
* **Geração e Retorno do QR Code:** A API gera o payload de conexão e retorna o código em formato **Base64**.
* **Interface do Usuário (Frontend):** Componente em React que consome o Base64 e renderiza o QR Code na tela, simulando o fluxo nativo do WhatsApp Web.

### 3. Análise de Riscos e Mitigações
* **Risco:** Perda de dados da sessão em caso de restart do container do gateway.
  * *Mitigação:* Configurar volumes persistentes no Docker (`volumes`) para o diretório de sessões do Baileys/Evolution API e salvar metadados no PostgreSQL.
* **Risco:** Exposição acidental do token global de administração da API de mensageria no front-end.
  * *Mitigação:* Toda comunicação com o gateway deve ocorrer exclusivamente via backend (Server-to-Server), utilizando variáveis de ambiente seguras na Vercel (`EVOLUTION_API_KEY`).

### 4. Boas Práticas e Checklist de Validação
* [ ] Validação de CORS restrito entre o painel Vercel e o servidor de mensageria.
* [ ] Teste de resiliência: derrubar o container do gateway e verificar a integridade da instância ao reiniciar.
* [ ] Garantir que o token da API esteja protegido por autenticação Bearer em todas as rotas internas.

---

## Fase 2: Persistência de Sessão e Espelhamento de Grupos

### 1. Objetivo da Fase
Monitorar o ciclo de vida da conexão do WhatsApp via Webhooks, garantir a persistência segura dos estados de autenticação e estruturar a escuta de mensagens de grupos (ex: links de afiliados do Mercado Livre).

### 2. Escopo Técnico e Arquitetura
* **Webhooks de Conexão (`connection.update`):** Configuração de escuta de eventos no gateway para capturar estados como `open` (conectado), `close` (desconectado) e `connecting`.
* **Tratamento de Desconexões:** Atualização automática do status no banco de dados do KOPI Ofertas para notificar visualmente o operador no painel em caso de queda de sessão ou expiração de token.
* **Captura de Mensagens de Grupos:** Implementação de listener para mensagens recebidas nos grupos espelhados, extraindo o corpo da mensagem, remetente e links de ofertas para processamento interno.

### 3. Análise de Riscos e Mitigações
* **Risco:** Sobrecarga do banco de dados principal com logs excessivos de eventos do WhatsApp.
  * *Mitigação:* Armazenar apenas o estado atual da conexão na tabela de instâncias e registrar eventos críticos em uma tabela de auditoria com retenção programada.
* **Risco:** Intermitência na entrega de Webhooks por falha de rede temporária.
  * *Mitigação:* Implementar mecanismo de *retry* (tentativas automáticas) no servidor receptor de webhooks e validação de assinatura de payload.

### 4. Boas Práticas e Checklist de Validação
* [ ] Implementação de logs estruturados para rastrear eventos de conexão e desconexão.
* [ ] Validação do fluxo de reconexão automática sem necessidade de escanear o QR Code novamente (quando o token de sessão persistido ainda for válido).
* [ ] Isolamento multi-tenant: garantir que instâncias de usuários diferentes jamais cruzem dados de mensagens ou grupos.

---

## Fase 3: Fila Assíncrona, Rate Limiting e Disparo Automatizado

### 1. Objetivo da Fase
Implementar o motor de disparos em massa e espelhamento utilizando uma fila assíncrona robusta (Redis / BullMQ) com controle estrito de *rate limiting* para mitigação de riscos de banimento (anti-spam).

### 2. Escopo Técnico e Arquitetura
* **Gerenciamento de Fila com Redis:** Utilização de BullMQ para enfileirar as mensagens de ofertas capturadas prontas para o reenvio aos grupos de destino.
* **Rate Limiting e Delay Obrigatório:** Aplicação de um intervalo rígido programado (ex: **delay mínimo de 20 segundos** entre cada mensagem enviada) para simular comportamento humano e evitar alertas dos algoritmos de segurança da Meta.
* **Painel de Controle de Disparos:** Interface para monitorar o status da fila (mensagens pendentes, enviadas, com erro) e pausar/retomar operações de forma imediata.

### 3. Análise de Riscos e Mitigações
* **Risco:** Banimento da linha de WhatsApp (*Shadowban* ou ban permanente) por excesso de velocidade nos envios.
  * *Mitigação:* Restrição técnica no código impedindo alteração do delay mínimo de segurança; proibição de uso de números sem histórico de aquecimento.
* **Risco:** Travamento da fila por falha de requisição em uma mensagem específica (ex: número inválido ou imagem corrompida).
  * *Mitigação:* Implementar política de *Dead Letter Queue* (DLQ) para isolar mensagens que falharam após 3 tentativas, permitindo análise posterior sem travar os demais disparos.

### 4. Boas Práticas e Checklist de Validação
* [ ] Testes de carga controlados na fila para verificar o comportamento do sistema sob volume elevado de ofertas.
* [ ] Auditoria de conformidade com as diretrizes de envio automatizado para preservar a reputação do número conectado.
* [ ] Alertas visuais críticos no dashboard do KOPI Ofertas caso o número seja desconectado abruptamente durante uma campanha de disparos.

---

## Conclusão e Próximos Passos

Este documento sela o ciclo de engenharia para o módulo de mensageria. Com estas três fases validadas, o **KOPI Ofertas** atinge um patamar de robustez comercial, garantindo estabilidade operacional, segurança de dados e mitigação de riscos de infraestrutura.