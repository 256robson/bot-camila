---
name: Ofertaria
description: Central de achados confiaveis para transformar produtos em ofertas prontas para divulgar.
colors:
  ink: "#172426"
  muted: "#728080"
  line: "#e2e9e7"
  paper: "#f6f8f6"
  white: "#ffffff"
  teal: "#087c73"
  teal-dark: "#075e59"
  mint: "#dff3ec"
  coral: "#ef725e"
  gold: "#f4b747"
rounded:
  sm: "9px"
  md: "10px"
  lg: "12px"
spacing:
  xs: "6px"
  sm: "10px"
  md: "18px"
  lg: "30px"
  xl: "42px"
typography:
  display:
    fontFamily: "Space Grotesk, sans-serif"
    fontSize: "32px"
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "normal"
  headline:
    fontFamily: "Space Grotesk, sans-serif"
    fontSize: "22px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "normal"
  body:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "normal"
  label:
    fontFamily: "DM Sans, sans-serif"
    fontSize: "10px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "1.5px"
components:
  button-primary:
    backgroundColor: "{colors.teal}"
    textColor: "{colors.white}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "13px 18px"
  button-secondary:
    backgroundColor: "{colors.white}"
    textColor: "{colors.teal}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "12px 18px"
  input:
    backgroundColor: "{colors.white}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    height: "48px"
  panel:
    backgroundColor: "{colors.white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "24px"
---

# Design System: Ofertaria

## Overview

**Creative North Star: "Central de achados confiaveis"**

Ofertaria e uma interface de operacao para transformar informacao de marketplace em divulgacao pronta. A linguagem combina a confianca de um centro de controle com a energia de uma boa descoberta: teal profundo organiza o ambiente, mint sinaliza seguranca e sucesso, enquanto coral e dourado marcam atencao e oportunidade.

A composicao e densa o bastante para uso recorrente, mas mantem cada decisao visivel. A barra lateral fixa cria orientacao constante; paineis claros separam tarefas; titulos em Space Grotesk dao personalidade e o corpo em DM Sans preserva leitura rapida. A profundidade vem de camadas tonais e sombras discretas, nunca de ornamentacao pesada.

**Key Characteristics:**
- Operacional e escaneavel
- Confianca expressa por teal, mint e estados explicitos
- Energia comercial reservada para reducoes e acoes
- Cantos suaves, superficies limpas e hierarquia firme

## Colors

A paleta equilibra um ambiente teal de alta confianca com uma base quase branca e dois acentos de oportunidade.

### Primary
- **Teal de operacao** (`{colors.teal}`): Acoes primarias, links ativos, estados conectados e elementos que conduzem o fluxo.
- **Teal profundo** (`{colors.teal-dark}`): Barra lateral e superficies de navegacao com maior autoridade.

### Secondary
- **Coral de destaque** (`{colors.coral}`): Avatar e sinais de atencao ou oportunidade comercial.
- **Dourado de oportunidade** (`{colors.gold}`): Marca da marca e enfase em descoberta.

### Tertiary
- **Mint de confirmacao** (`{colors.mint}`): Sucesso, seguranca, disponibilidade e estados aprovados.

### Neutral
- **Tinta grafite** (`{colors.ink}`): Titulos, texto principal e informacao de alta prioridade.
- **Cinza informativo** (`{colors.muted}`): Texto auxiliar, metadados e instrucoes.
- **Papel frio** (`{colors.paper}`): Fundo geral da area de trabalho.
- **Linha clara** (`{colors.line}`): Divisores e contornos discretos.
- **Branco de superficie** (`{colors.white}`): Paineis, campos e areas de leitura.

### Named Rules
**The Signal Scarcity Rule.** Coral e dourado devem marcar oportunidade ou identidade; teal e mint carregam a maior parte dos estados funcionais.

## Typography

**Display Font:** Space Grotesk (with sans-serif)
**Body Font:** DM Sans (with sans-serif)
**Label/Mono Font:** DM Sans for uppercase labels

**Character:** Space Grotesk torna titulos compactos e reconheciveis. DM Sans entrega leitura neutra, humana e eficiente para informacao operacional.

### Hierarchy
- **Display** (700, 32px, 1.1): Saudacao principal e momentos de entrada no workspace.
- **Headline** (700, 22px, 1.2): Cabecalhos de paineis e secoes.
- **Title** (600–700, 16–18px, 1.3): Nomes de produtos, controles e itens de historico.
- **Body** (400, 14px, 1.5): Instrucoes, descricoes e dados de apoio.
- **Label** (700, 10px, 1.5px, uppercase): Kicker de secao, contexto temporal e navegacao secundaria.

### Named Rules
**The Fast Scan Rule.** Titulos identificam a tarefa; labels contextualizam; metadados nunca competem com preco, reducao ou acao.

## Layout

O shell usa uma barra lateral fixa de 238px e uma area de trabalho fluida com padding lateral proporcional ao viewport. O conteudo principal organiza o resumo em tres colunas, o gerador em uma grade de duas colunas e a atividade em uma tabela de cinco campos. Paineis usam espacamento interno de 24px e a pagina mantem um ritmo de 6, 10, 18, 30 e 42px.

Em telas menores, a barra lateral deve ceder espaco para navegacao compacta e as grades devem colapsar para uma coluna sem reduzir a clareza dos controles. Formularios, preview e historico precisam manter alvos de toque estaveis e permitir leitura horizontal apenas onde a tabela exigir.

## Elevation & Depth

O sistema usa camadas tonais como estrutura primaria: teal profundo para navegacao, papel para o canvas e branco para superficies de trabalho. A sombra existente e ambient e de baixo contraste (`0 14px 38px #17332d0b`), usada para separar paineis do canvas sem fazer a interface parecer flutuante.

### Named Rules
**The Quiet Surface Rule.** A superficie repousa limpa; profundidade deve explicar agrupamento ou estado, nunca decorar.

## Shapes

A forma e suavemente arredondada, com 9px para controles e 10–12px para marca e paineis. Bordas sao finas e claras, reservadas a campos, divisores e estados de navegacao. Badges e status usam pildoras apenas quando a forma comunica estado; o restante permanece em retangulos de cantos suaves.

## Components

### Buttons
- **Shape:** Cantos suaves de 9px (`{rounded.sm}`), com altura estavel e texto de acao curto.
- **Primary:** Teal de operacao com texto branco; preenchimento observado de 13px 18px.
- **Hover / Focus:** Escurecer para teal profundo, preservar contraste e exibir foco visivel sem deslocar o layout.
- **Secondary / Ghost / Tertiary:** Branco com contorno claro ou acao textual teal; usados para descartar, editar e navegar.

### Cards / Containers
- **Corner Style:** 12px nos paineis principais; 9px em notas e itens de navegacao.
- **Background:** Branco sobre papel frio; teal profundo reservado ao shell.
- **Shadow Strategy:** Sombra ambiental minima e separacao tonal.
- **Border:** Linha clara em controles e separadores; paineis priorizam contraste tonal.
- **Internal Padding:** 24px em paineis e 18px em controles compactos.

### Inputs / Fields
- **Style:** Campo branco, linha clara, canto de 9px e altura minima de 48px.
- **Focus:** Borda teal e anel de foco visivel; nao depender apenas de mudanca de cor.
- **Error / Disabled:** Usar coral para erro e reduzir contraste apenas em controles realmente indisponiveis.

### Navigation
- **Style:** Barra lateral fixa teal profundo, marca em Space Grotesk e links DM Sans sem serifa.
- **Default / Hover / Active:** Links em teal claro; hover e ativo usam camada branca translucida e texto branco.
- **Mobile treatment:** Colapsar a navegacao sem perder o acesso a Nova oferta, Historico e Telegram.

### Signature Component
- **Oferta validada:** Preview combina imagem real, tag de marketplace, titulo, preco atual, reducao e disponibilidade. O status de revisao deve permanecer visivel ate a aprovacao humana.

## Do's and Don'ts

### Do:
- **Do** priorizar preco, reducao, disponibilidade e proxima acao em cada bloco de oferta.
- **Do** usar mint para confirmacoes e estados de seguranca que o operador precisa reconhecer rapidamente.
- **Do** manter labels curtos, em caixa alta e com tracking amplo para orientar a varredura.
- **Do** preservar o contraste entre shell teal, canvas papel e superficies brancas.

### Don't:
- **Don't** tratar paginas de colecao como se fossem anuncios individuais.
- **Don't** usar coral ou dourado como preenchimento dominante de telas operacionais.
- **Don't** esconder a necessidade de aprovacao humana antes do envio ao Telegram.
- **Don't** fabricar metricas, depoimentos ou provas de conversao.
