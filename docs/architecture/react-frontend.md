# Arquitetura do frontend React

## Decisão

O frontend será uma aplicação React construída com Vite e fica em `src/`.
Durante o desenvolvimento, o Vite roda separado do backend e encaminha chamadas
`/api` para o servidor Python/WSGI. Em produção, o build de `frontend/` poderá
ser servido pelo backend.

## Responsabilidades

- **React/Vite:** telas, navegação, estados de carregamento e apresentação.
- **Backend/API:** autenticação, sessão, autorização por tenant, assinatura,
  pagamentos e métricas. A implementação atual em Python/WSGI permanece como
  etapa de transição.
- **API:** contrato JSON versionável sob `/api`.
- **tokens.css:** fonte compartilhada de cores, tipografia, espaçamento e
  superfícies visuais.
- **Asaas:** gateway definido para cobranças e webhooks de assinatura.
- **Supabase/PostgreSQL:** destino da persistência multi-tenant com RLS.

## Primeiro contrato do dashboard

O frontend ficará preparado para consumir `GET /api/dashboard`:

```json
{
  "tenant": { "name": "Achadinhos do Robson" },
  "period": { "label": "Hoje" },
  "metrics": {
    "links_shared": 17,
    "offers_generated": 28,
    "copies_shared": 17,
    "pending_approval": 8,
    "best_discount": 42
  },
  "subscription": {
    "status": "active",
    "days_remaining": 18,
    "grace_hours_remaining": 0
  }
}
```

Enquanto esse endpoint não estiver disponível, o frontend usa uma fixture local
marcada como demonstrativa. A fixture não representa dados reais do tenant.

O MVP prioriza cadastro de oferta, geração de copies para WhatsApp, Facebook e
Instagram e inclusão de UTMs. Integrações profundas com APIs de marketplaces
ficam fora da primeira versão.

## Sessão e rotas

O backend continua responsável por criar e validar cookies de sessão. A migração
do login para React acontecerá depois que o endpoint de sessão e a seleção de
tenant estiverem definidos. Até lá, o login atual continua preservado.

## Próximos contratos

1. `POST /api/auth/login`
2. `GET /api/tenants`
3. `GET /api/dashboard`
4. `POST /api/offers/preview`
5. `POST /api/offers/copies`
6. `GET /api/billing/status`
7. `POST /api/billing/webhooks/asaas`
