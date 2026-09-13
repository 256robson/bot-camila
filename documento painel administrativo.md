# 📄 Documento de Especificação Técnica e Funcional — Painel Kopi SaaS
**Versão:** 1.0.0  
**Escopo:** Mapeamento integral e arquitetura de dados do Painel Administrativo (Menu Lateral)  
**Diretriz Arquitetural Principal:** O acesso técnico ao SaaS (*Access Gate*) é estritamente governado pelo status financeiro ativo no Módulo de Assinaturas e Recorrência.

---

## 1. MÓDULO: DASHBOARD GERAL
* **Rota Frontend:** `#/dashboard`
* **Propósito Executivo:** Central de comando macro para análise rápida de indicadores de saúde operacional e financeira.
* **Componentes da Tela:**
  * Bloco de Destaque (*Gerador de Ofertas* via links do Mercado Livre).
  * Grade de Indicadores Principais (KPIs).
  * Gráficos Analíticos (Crescimento de Clientes e Receita Mensal).
  * Alerta de Ação Antecipada (Risco de Churn) e Próximos Movimentos.
  * Tabela Resumida de Clientes Recentes.
* **Mapeamento de Dados (De / Para):**
  * **Clientes Ativos:** `SELECT COUNT(customer_id) FROM subscriptions WHERE status = 'active' AND current_period_end > NOW()`
  * **Receita do Mês:** `SELECT SUM(amount) FROM transactions WHERE status = 'paid' AND date >= START_OF_MONTH`
  * **MRR (Monthly Recurring Revenue):** Soma do valor recorrente líquido de todas as assinaturas ativas.
  * **Churn Rate:** `(Cancelamentos no mês / Base ativa no início do mês) * 100`
  * **Processador de Ofertas:** Requisição `POST /api/v1/parser/meli` contendo a URL fornecida, retornando metadados extraídos do produto.

---

## 2. MÓDULO: CLIENTES
* **Rota Frontend:** `#/customers`
* **Propósito Executivo:** Gestão do ciclo de vida, dados cadastrais e histórico de comportamento da base de clientes.
* **Regra de Negócio:** Centraliza o relacionamento e reflete instantaneamente o estado de adimplência cruzado com a assinatura.
* **Mapeamento de Dados (De / Para):**
  * **Tabela Principal:** `customers` (ID, nome, e-mail, documento, data de criação).
  * **Joins Obrigatórios:** `subscriptions` (status atual) e `invoices` (para somar o LTV / receita gerada histórica).
  * **Endpoints de API:** 
    * `GET /api/v1/customers` (Com paginação por cursor, filtros de status e busca textual).
    * `GET /api/v1/customers/{id}` (Detalhes e histórico individual).

---

## 3. MÓDULO: FINANCEIRO
* **Rota Frontend:** `#/finance`
* **Propósito Executivo:** Controle de fluxo de caixa bruto, extrato de transações, faturas emitidas e conciliação com gateways de pagamento.
* **Regra de Negócio:** Imutabilidade dos registros de pagamento confirmados.
* **Mapeamento de Dados (De / Para):**
  * **Tabelas de Origem:** `transactions`, `invoices`, `gateway_logs`.
  * **Fontes Externas:** Webhooks de gateways (Stripe, Mercado Pago) atualizando automaticamente o status de faturas (`paid`, `pending`, `failed`).
  * **Endpoint de API:** `GET /api/v1/finance/transactions?range={start_date}&end_date={end_date}`.

---

## 4. MÓDULO: ASSINATURAS E RECORRÊNCIA
* **Rota Frontend:** `#/subscriptions`
* **Propósito Executivo:** O núcleo monetário e de permissões do SaaS. Controla vigências, ciclos de renovação e o bloqueio/liberação de acesso.
* **Regra de Negócio Crítica:** **O status financeiro comanda o acesso técnico.** Se `status != 'active'` ou `current_period_end < NOW()`, o middleware de autenticação bloqueia o acesso do usuário ao sistema.
* **Mapeamento de Dados (De / Para):**
  * **Tabelas de Origem:** `plans` (tabelas de preços e periodicidade) e `subscriptions` (vínculos ativos, datas de início/fim).
  * **Endpoint de API:** `GET /api/v1/subscriptions?status=active,past_due`.

---

## 5. MÓDULO: PROJEÇÕES E MÉTRICAS
* **Rota Frontend:** `#/metrics`
* **Propósito Executivo:** Visão preditiva de longo prazo, exibindo métricas avançadas como LTV estimado, CAC, MRR projetado e curvas de crescimento.
* **Regra de Negócio:** Dados analíticos processados por rotinas em background (*cron jobs*) para evitar lentidão no banco principal.
* **Mapeamento de Dados (De / Para):**
  * **Tabela de Sumário:** `financial_projections` (populada diariamente por agregação histórica).
  * **Endpoint de API:** `GET /api/v1/metrics/projections?months=12`.

---

## 6. MÓDULO: OPERACIONAL
* **Rota Frontend:** `#/operational`
* **Propósito Executivo:** Central de utilitários operacionais e processamento de dados sob demanda (como o motor de parsing de links do Mercado Livre e gerenciamento de filas).
* **Regra de Negócio:** Processamento assíncrono obrigatório para evitar o bloqueio da interface do usuário.
* **Mapeamento de Dados (De / Para):**
  * **Filas de Tarefas:** Integração com sistema de *Job Queues* (ex: BullMQ / Celery).
  * **Tabela de Logs Operacionais:** `offer_logs` ou `task_history` para rastrear execuções passadas.

---

## 7. MÓDULO: CONFIGURAÇÕES
* **Rota Frontend:** `#/settings`
* **Propósito Executivo:** Gerenciamento de parâmetros do workspace, dados da empresa, perfis de acesso e chaves de API.
* **Regra de Negócio:** Acesso restrito estritamente a usuários com perfil de `Admin`. Chaves de API e segredos devem ser criptografados em nível de coluna (`AES-256`) no banco.
* **Mapeamento de Dados (De / Para):**
  * **Tabelas de Origem:** `workspaces`, `users`, `api_keys`.
  * **Endpoint de API:** `PUT /api/v1/workspace/settings`.

---

## 8. MÓDULO: LOGS E AUDITORIA
* **Rota Frontend:** `#/audit-logs`
* **Propósito Executivo:** Rastreabilidade cronológica de todas as ações administrativas executadas na plataforma para fins de *compliance* e segurança.
* **Regra de Negócio:** Imutabilidade absoluta. Nenhum usuário pode apagar ou editar registros desta tabela.
* **Mapeamento de Dados (De / Para):**
  * **Tabela de Origem:** `audit_logs` (Campos obrigatórios: `user_id`, `action`, `ip_address`, `payload_json`, `created_at`).
  * **Endpoint de API:** `GET /api/v1/audit-logs?limit=50&sort=desc`.