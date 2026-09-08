# SHIP CHECKLIST

## Status geral

- [ ] Pronto para produção
- [x] Funciona mas precisa de flag
- [x] Bloqueante (não pode ir sem isso)

## ✅ O que está funcional e testado

### Fluxo principal do domínio
- [x] Processamento de oferta: resolve URL, extrai produto, aplica código de afiliado, salva captura e gera publicação.
- [x] Rejeição de link que não é produto real.
- [x] Rejeição de produto sem estoque antes de persistir.
- [x] Cálculo de redução de preço vs. captura anterior.
- [x] Persistência em SQLite com status e histórico.

### Autenticação e segurança básica
- [x] Validação de CPF com dígitos verificadores.
- [x] Criação de usuário e sessão com CSRF.
- [x] Registro do primeiro administrador com CPF criptografado.
- [x] Regras de acesso e autorização de sessão.
- [x] Tenants e memberships formalizados no banco, com backfill de usuários existentes.
- [x] Usuários novos vinculados a um tenant e com papel definido.

### Publicação local e manual
- [x] Geração de texto para publicação manual.
- [x] Fluxo de prévia de oferta no backend WSGI.

## ⚠️ Funciona, mas precisa de flag

- [x] Bot de ofertas funcional em ambiente local, mas não deve ser exposto ao público.
- [x] Fluxo de Telegram preparado, mas exigindo aprovação explícita e não validado em produção real.
- [x] Uso de SQLite em ambiente local com migração básica, mas sem hardening operacional completo.
- [x] Backend com login e sessão, mas ainda dependente de variáveis de ambiente e de um rede local controlada.
- [x] Interface React conectada ao backend autenticado para login e geração de prévia real.
- [x] Interface demonstrativa e métricas administrativas antigas continuam fora do escopo funcional do MVP.

## 🚫 Bloqueante para produção

- [x] Falta política clara de deploy e exposição pública; o ambiente é explicitamente local-only.
- [x] Configuração de chaves e segredos depende de variáveis hardcoded no shell/ambiente local.
- [x] Não há fallback seguro para ausência de dependências críticas (ex.: criptografia/segredo do CPF).
- [x] O backend usa uma camada de fetch e parsing HTML de Mercado Livre sem robustez real para mudanças de site, rate limit, timeouts e erros de rede.
- [x] Não há observabilidade/monitoramento/alerta de falha operacional em produção.
- [x] A autenticação web é funcional, mas a senha do admin e o funcionamento geral ainda não foram validados em um ambiente real de internet.
- [x] Telegram e integrações externas precisam de mecanismos de retry, timeout, sanitização e logs de falha.
- [x] A UI React demonstra dashboard, mas não representa um painel conectado ao backend e com dados reais.

## Resumo executivo

O projeto tem uma base sólida para desenvolvimento local e para a lógica central do bot: resolver link, extrair produto, aplicar afiliado, comparar preços, salvar captura e gerar publicação. Isso está validado por testes automatizados.

O problema é que a camada de produção ainda não está fechada: o ambiente foi desenhado para uso local, há dependências que exigem configuração manual e não existem proteções suficientes para expor o sistema em produção.

Portanto, a decisão correta é:
- manter o núcleo funcional em modo controlado;
- bloquear o uso em produção pública;
- liberar apenas com feature flags e hardening operacional antes do deploy.

## Critério de release

Só liberar para produção após:
1. Configuração segura de segredos em ambiente real.
2. Timeouts, retry e tratamento de erros para fetch e integrações.
3. Monitoramento/logging e alertas.
4. Deploy por ambiente separado com TLS, reverse proxy e políticas de autenticação.
5. Validação real do fluxo de Telegram e do backend em produção-like.
6. Separação definitiva entre métricas administrativas demonstrativas e dados reais do MVP.
