# KOPI - RESUMO EXECUTIVO DE DECISÕES E ESCOPO DO MVP

Este documento consolida todas as definições estratégicas, regras de negócio e arquitetura acordadas para o lançamento do SaaS **Kopi**.

---

## 1. Visão Geral do Produto e Posicionamento
* **Nome Oficial:** Kopi (Curto, sonoro, derivado de *Copy* com apelo tecnológico em "K").
* **Proposta de Valor:** Descomplicar a rotina do afiliado de e-commerce, entregando ofertas organizadas e formatadas com cliques rápidos para distribuição.
* **Modelo de Negócio (Lançamento):** MVP Comercial focado em velocidade de tração e validação de mercado, utilizando estratégia de preço fixo para membros fundadores ("Founding Members") com reajustes previstos para futuras melhorias.

---

## 2. Escopo do MVP Comercial (O que entra na Versão 1)
* **Sem Integrações Complexas de API:** O foco inicial não é conectar APIs de e-commerce (como Shopee, Amazon ou Mercado Livre), mas sim resolver a dor operacional de organizar e copiar ofertas.
* **Funcionalidade Principal (1-Click Copy):** Cadastro de ofertas com links de afiliado e geração automática de cópias promocionais formatadas para:
  * Grupos de WhatsApp (com emojis e formatação de negrito).
  * Grupos de Facebook (copy pronta para colar).
  * Perfil/Bio e Stories do Instagram.
* **Geração Automática de UTMs:** Inclusão de parâmetros de rastreio direto nos links para o afiliado medir conversões em suas campanhas.

---

## 3. Decisões Técnicas e Arquiteturais
* **Autenticação:** Login Social Google integrado obrigatoriamente na 1ª versão para zerar o atrito de cadastro.
* **Arquitetura Multi-tenant:** Sistema totalmente isolado por cliente. Um usuário (e-mail/ID) pertence a um único tenant por vez para garantir segurança e simplicidade no controle de permissões.
* **Stack Tecnológica Recomendada:**
  * **Frontend:** React / Next.js com Tailwind CSS (foco em velocidade e UI limpa).
  * **Backend / Banco de Dados:** PostgreSQL (via Supabase) com Row Level Security (RLS) ativo.
  * **Gateway de Pagamento:** Asaas ou Mercado Pago para automação de assinaturas via PIX e Cartão.
  * **E-mails Transacionais:** Resend para recuperação de senha e avisos de fatura.

---

## 4. Estrutura de Banco de Dados (Schema SQL Base)

```sql
-- Tabela de Tenants (Empresas / Afiliados)
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    plan_tier VARCHAR(50) DEFAULT 'founding_member',
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Tabela de Produtos / Ofertas Base
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    original_price NUMERIC(10, 2),
    promo_price NUMERIC(10, 2) NOT NULL,
    image_url TEXT,
    affiliate_link TEXT NOT NULL,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Tabela de Cópias Promocionais por Canal
CREATE TABLE promotional_copies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    platform VARCHAR(50) NOT NULL, -- 'whatsapp', 'facebook', 'instagram_bio'
    copy_text TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```
