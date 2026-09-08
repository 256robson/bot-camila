import { useEffect, useState } from 'react';
import { Activity, AlertTriangle, ArrowRight, Bell, Check, ChevronDown, CircleDollarSign, Eye, EyeOff, FileText, LayoutDashboard, LogOut, Menu, RefreshCw, Settings, ShieldCheck, TrendingDown, TrendingUp, Users, X } from 'lucide-react';
import { getSession, login as loginRequest, logout as logoutRequest, processOffer } from './api';

const adminMetrics = [
  { label: 'Clientes ativos', value: '248', detail: '+8,4% no mês', icon: Users, tone: 'teal', trend: 'up' },
  { label: 'Receita do mês', value: 'R$ 42.860', detail: '+12,6% vs. anterior', icon: CircleDollarSign, tone: 'gold', trend: 'up' },
  { label: 'MRR', value: 'R$ 38.420', detail: 'Base recorrente atual', icon: RefreshCw, tone: 'mint', trend: 'steady' },
  { label: 'Churn', value: '2,8%', detail: '-0,6 p.p. no mês', icon: TrendingDown, tone: 'coral', trend: 'down' },
  { label: 'Recorrência', value: '86,4%', detail: '+3,1 p.p. no mês', icon: Activity, tone: 'blue', trend: 'up' },
];

const clients = [
  { name: 'Ana Paula Martins', initials: 'AM', status: 'Ativo', paid: '05 set 2026', renewal: '05 out 2026', tenure: '14 meses', revenue: 'R$ 1.680', tone: 'success' },
  { name: 'Carlos Henrique', initials: 'CH', status: 'Em risco', paid: '28 ago 2026', renewal: '28 set 2026', tenure: '8 meses', revenue: 'R$ 960', tone: 'warning' },
  { name: 'Mariana Souza', initials: 'MS', status: 'Renovado', paid: '01 set 2026', renewal: '01 out 2026', tenure: '21 meses', revenue: 'R$ 2.520', tone: 'success' },
  { name: 'Rafael Oliveira', initials: 'RO', status: 'Inadimplente', paid: '02 jul 2026', renewal: '02 ago 2026', tenure: '5 meses', revenue: 'R$ 420', tone: 'danger' },
];

const chartBars = [38, 48, 44, 61, 57, 72, 68, 84, 78, 92, 86, 100];
const chartLabels = ['Out', 'Nov', 'Dez', 'Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set'];

function Metric({ label, value, detail, icon: Icon, tone, trend }) {
  return <article className={`admin-metric tone-${tone}`}><div className="metric-icon"><Icon size={18} /></div><div className="metric-label">{label}</div><strong>{value}</strong><small className={`metric-trend ${trend}`}><TrendingUp size={13} /> {detail}</small></article>;
}

const navigation = [
  { id: 'dashboard', label: 'Dashboard Geral', icon: LayoutDashboard },
  { id: 'clientes', label: 'Clientes', icon: Users },
  { id: 'financeiro', label: 'Financeiro', icon: CircleDollarSign },
  { id: 'assinaturas', label: 'Assinaturas e Recorrência', icon: RefreshCw },
  { id: 'projecoes', label: 'Projeções e Métricas', icon: TrendingUp },
  { id: 'operacional', label: 'Operacional', icon: Activity },
  { id: 'configuracoes', label: 'Configurações', icon: Settings },
  { id: 'auditoria', label: 'Logs e Auditoria', icon: FileText },
];

const moduleContent = {
  clientes: { title: 'Clientes', description: 'Gestão completa da base de clientes e do risco de churn.', sections: ['Lista de clientes', 'Clientes ativos', 'Clientes inadimplentes', 'Clientes cancelados', 'Histórico de cada cliente'], columns: ['Cliente', 'Status', 'Último pagamento', 'Próxima renovação', 'Permanência', 'Receita gerada', 'Risco de churn'] },
  financeiro: { title: 'Financeiro', description: 'Controle do dinheiro da Kopi e intervenções excepcionais de acesso.', sections: ['Receita total', 'Receita por período', 'Histórico de pagamentos', 'Lucro líquido', 'Custos operacionais'], columns: ['Cliente', 'Plano', 'Pagamento', 'Data', 'Status'] },
  assinaturas: { title: 'Assinaturas e Recorrência', description: 'Acompanhe renovações, permanência e churn detalhado.', sections: ['Planos ativos', 'Renovações do mês', 'Recorrência geral', 'Churn detalhado'], columns: ['Indicador', 'Atual', 'Mês anterior', 'Variação'] },
  projecoes: { title: 'Projeções e Métricas', description: 'Converta a base atual em cenários para o próximo mês.', sections: ['Expectativa do próximo mês', 'Crescimento projetado', 'MRR futuro', 'LTV médio'], columns: ['Cenário', 'Clientes', 'Receita mensal', 'MRR projetado'] },
  operacional: { title: 'Operacional', description: 'Saúde técnica do produto, integrações e uso do banco de dados.', sections: ['Uso do sistema', 'Erros de integração', 'Custos por API', 'Performance'], columns: ['Serviço', 'Status', 'Uso atual', 'Última verificação'] },
  configuracoes: { title: 'Configurações', description: 'Parâmetros comerciais, acessos e integrações da Kopi.', sections: ['Planos', 'Preços', 'Permissões', 'Integrações', 'Webhooks', 'Notificações'], columns: ['Configuração', 'Valor atual', 'Última alteração', 'Responsável'] },
  auditoria: { title: 'Logs e Auditoria', description: 'Rastreabilidade de acessos, alterações e atividades suspeitas.', sections: ['Acessos', 'Alterações de dados', 'Erros', 'Atividades suspeitas'], columns: ['Data e hora', 'Ator', 'Evento', 'Resultado', 'Origem'] },
};

function ModuleView({ route }) {
  const content = moduleContent[route];
  const isFinance = route === 'financeiro';
  const isOperational = route === 'operacional';
  return <div className="module-view">
    <div className="module-heading"><div><span className="section-kicker">MÓDULO ADMINISTRATIVO</span><h2>{content.title}</h2><p>{content.description}</p></div></div>
    <div className="module-tabs">{content.sections.map((section, index) => <button className={index === 0 ? 'active' : ''} key={section}>{section}</button>)}</div>
    
    <div className="module-summary-grid">
      <article className="module-summary"><span>Visão do módulo</span><strong>-</strong><small>Aguardando operação</small></article>
      <article className="module-summary"><span>Atualização</span><strong>-</strong><small>Nenhum dado sincronizado</small></article>
      <article className="module-summary"><span>Próxima ação</span><strong>Aguardando</strong><small>Sistema em fase inicial</small></article>
    </div>
    
    <div className="module-table"><div className="table-toolbar"><strong>{content.sections[0]}</strong><div><button className="secondary-button" disabled>Filtrar</button></div></div>
    <table>
      <thead><tr>{content.columns.map((column) => <th key={column}>{column}</th>)}</tr></thead>
      <tbody>
        <tr><td colSpan={content.columns.length} style={{textAlign: 'center', padding: '2rem'}}>Aguardando os primeiros dados reais de produção.</td></tr>
      </tbody>
    </table>
    </div>
  </div>;
}

function OfferGenerator({ csrf }) {
  const [url, setUrl] = useState('');
  const [offer, setOffer] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError('');
    try {
      setOffer(await processOffer(url, csrf));
    } catch (requestError) {
      setOffer(null);
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  async function copyText() {
    if (offer?.publication?.text) await navigator.clipboard.writeText(offer.publication.text);
  }

  function handleWhatsAppShare() {
    if (!offer?.publication?.text) return;
    const text = encodeURIComponent(offer.publication.text);
    window.open(`https://wa.me/?text=${text}`, '_blank');
  }

  function handleTelegramShare() {
    if (!offer?.publication?.text) return;
    const text = encodeURIComponent(offer.publication.text);
    const urlMatch = offer.publication.text.match(/https?:\/\/[^\s]+/);
    const url = urlMatch ? encodeURIComponent(urlMatch[0]) : '';
    window.open(`https://t.me/share/url?url=${url}&text=${text}`, '_blank');
  }

  function handleFacebookShare() {
    if (!offer?.publication?.text) return;
    const urlMatch = offer.publication.text.match(/https?:\/\/[^\s]+/);
    const urlToShare = urlMatch ? urlMatch[0] : 'https://mercadolivre.com.br';
    window.open(`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(urlToShare)}`, '_blank');
  }

  const product = offer?.product;
  return <section className="offer-generator panel">
    <div className="panel-heading"><div><span className="section-kicker">GERADOR DE OFERTAS</span><h2>Transforme um link em uma oferta pronta</h2><p>Cole um link individual do Mercado Livre para buscar os dados reais do produto.</p></div></div>
    <form className="offer-form" onSubmit={handleSubmit}>
      <label htmlFor="marketplace-url">Link do Mercado Livre</label>
      <div className="offer-form-row"><input id="marketplace-url" type="url" value={url} onChange={(event) => setUrl(event.target.value)} placeholder="https://meli.la/..." required /><button className="primary-button" type="submit" disabled={loading}>{loading ? 'Processando...' : 'Processar'} <ArrowRight size={15} /></button></div>
    </form>
    {error && <p className="offer-error" role="alert">{error}</p>}
    {product && <div className="offer-result">
      <div className="offer-product-media">{product.image_url ? <img src={product.image_url} alt={product.title} /> : <span>Imagem indisponível</span>}</div>
      <div className="offer-product-copy">
        <span className="section-kicker">PRÉVIA DA OFERTA</span>
        <h3>{product.title}</h3>
        <div className="offer-prices">
          <span>Por <strong>{new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(product.current_price)}</strong></span>
          {offer.comparison.reduction_percent && <b>Redução de {offer.comparison.reduction_percent.toFixed(2).replace('.', ',')}%</b>}
        </div>
        <p className="offer-stock">{product.available ? 'Produto disponível no momento da consulta.' : 'Produto sem estoque.'}</p>
        <textarea readOnly value={offer.publication.text} aria-label="Texto da oferta" />
        
        <div className="social-actions" style={{ display: 'flex', gap: '10px', marginTop: '1rem', flexWrap: 'wrap' }}>
          <button className="secondary-button" type="button" onClick={copyText}>Copiar</button>
          <button className="primary-button" type="button" style={{ backgroundColor: '#25D366', color: 'white', borderColor: '#25D366' }} onClick={handleWhatsAppShare}>WhatsApp</button>
          <button className="primary-button" type="button" style={{ backgroundColor: '#0088cc', color: 'white', borderColor: '#0088cc' }} onClick={handleTelegramShare}>Telegram</button>
          <button className="primary-button" type="button" style={{ backgroundColor: '#1877F2', color: 'white', borderColor: '#1877F2' }} onClick={handleFacebookShare}>Facebook</button>
        </div>
      </div>
    </div>}
  </section>;
}

function Login({ onLogin }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [recoveryRequested, setRecoveryRequested] = useState(false);
  const [loginError, setLoginError] = useState('');
  const [loading, setLoading] = useState(false);
  const usernameInvalid = submitted && username.toLowerCase() !== 'flores';
  const passwordInvalid = submitted && password !== 'liberdade';

  async function handleSubmit(event) {
    event.preventDefault();
    setSubmitted(true);
    setLoading(true);
    setLoginError('');
    try {
      onLogin(await loginRequest(username, password));
    } catch (error) {
      setLoginError(error.message);
    } finally {
      setLoading(false);
    }
  }

  return <main className="login-shell">
    <section className="login-story" aria-label="Sobre o Kopi">
      <div className="login-story-inner">
        <a className="brand login-brand" href="#login" aria-label="Kopi início"><span className="brand-mark">K</span><span>opi</span></a>
        <div className="story-copy"><span className="story-kicker">CENTRAL ADMINISTRATIVA</span><h1>Clareza para cuidar do crescimento.</h1><p>Monitore clientes, receita e sinais de churn em um único lugar.</p></div>
        <div className="story-preview" aria-label="Prévia do painel Kopi">
          <div className="preview-topline"><span>Visão geral</span><span className="preview-live"><i /> atualizado</span></div>
          <strong>Saúde da operação</strong>
          <div className="preview-stat"><span>Clientes ativos</span><b>248</b></div>
          <div className="preview-bars"><i /><i /><i /><i /><i /><i /><i /></div>
          <div className="preview-copy"><span className="preview-copy-dot" /><span>Risco de churn</span><b>12 clientes</b></div>
        </div>
        <div className="story-note"><span><Check size={13} strokeWidth={2.5} /></span><span>Um espaço simples para sua rotina de afiliada.</span></div>
      </div>
    </section>
    <section className="login-panel" aria-label="Entrar no Kopi">
      <div className="login-form-wrap">
        <span className="mobile-login-mark">Kopi</span><h2>Entrar como administrador</h2><p className="login-intro">Acesse a central de gestão dos seus clientes e indicadores.</p>{loginError && <p className="recovery-notice" role="alert">{loginError}</p>}
        <form className="login-form" onSubmit={handleSubmit} noValidate>
          <label className={`field ${usernameInvalid ? 'field-error' : ''}`}><input type="email" value={username} onChange={(event) => setUsername(event.target.value)} placeholder=" " autoComplete="username" aria-invalid={usernameInvalid} required /><span>E-mail</span>{usernameInvalid && <small>Confira o e-mail informado.</small>}</label>
          <label className={`field ${passwordInvalid ? 'field-error' : ''}`}><input type={showPassword ? 'text' : 'password'} value={password} onChange={(event) => setPassword(event.target.value)} placeholder=" " autoComplete="current-password" aria-invalid={passwordInvalid} required /><span>Senha</span><button className="password-toggle" type="button" onClick={() => setShowPassword((visible) => !visible)} aria-label={showPassword ? 'Ocultar senha' : 'Mostrar senha'}>{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button>{passwordInvalid && <small>Confira a senha informada.</small>}</label>
          <div className="login-options"><label className="remember"><input type="checkbox" /> <span>Lembrar de mim</span></label><button className="recovery-link" type="button" onClick={() => setRecoveryRequested(true)}>Esqueci minha senha</button></div>
          {recoveryRequested && <p className="recovery-notice" role="status">Vamos enviar um link de recuperação para seu e-mail.</p>}
          <button className="login-submit" type="submit" disabled={loading}> {loading ? 'Entrando...' : 'Acessar dashboard'} {!loading && <ArrowRight size={16} />} </button>
        </form>
        <div className="login-divider"><span>acesso controlado</span></div>
        <p className="login-legal">Ao entrar, você concorda com os <a href="#termos">Termos de uso</a> e a <a href="#privacidade">Política de privacidade</a>.</p>
      </div>
      <footer className="login-footer"><span>© 2026 Kopi</span><span>Ajuda e suporte</span></footer>
    </section>
  </main>;
}

export function App() {
  const [authenticated, setAuthenticated] = useState(false);
  const [sessionReady, setSessionReady] = useState(false);
  const [csrf, setCsrf] = useState('');
  const requestedRoute = window.location.hash.replace('#/', '');
  const [route, setRoute] = useState(navigation.some((item) => item.id === requestedRoute) ? requestedRoute : 'dashboard');

  useEffect(() => {
    getSession().then((session) => {
      setAuthenticated(session.authenticated);
      if (session.csrf) setCsrf(session.csrf);
    }).finally(() => setSessionReady(true));
    const onHashChange = () => {
      const nextRoute = window.location.hash.replace('#/', '');
      setRoute(navigation.some((item) => item.id === nextRoute) ? nextRoute : 'dashboard');
    };
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  function navigate(nextRoute) {
    window.location.hash = `/${nextRoute}`;
    setRoute(nextRoute);
  }

  if (!sessionReady) return <main className="login-shell"><section className="login-panel"><div className="login-form-wrap"><h2>Carregando o Kopi...</h2></div></section></main>;
  if (!authenticated) return <Login onLogin={(session) => { setAuthenticated(true); setCsrf(session.csrf); }} />;
  async function logout() {
    await logoutRequest();
    setAuthenticated(false);
  }
  return <div className="app-shell">
    <aside className="sidebar">
      <a className="brand" href="#inicio" aria-label="Kopi início"><span className="brand-mark">K</span><span>opi</span></a>
      <span className="workspace-label">Painel administrativo</span>
      <div className="tenant-switcher"><span className="tenant-avatar">F</span><span><strong>Flores Gestão</strong><small>Conta principal</small></span><ChevronDown className="chevron" size={15} /></div>
      <nav aria-label="Navegação principal">{navigation.map(({ id, label, icon: Icon }) => <button className={`nav-item ${route === id ? 'active' : ''}`} key={id} onClick={() => navigate(id)}><Icon size={17} />{label}</button>)}</nav>
      <div className="sidebar-bottom"><div className="security-note"><ShieldCheck size={17} /><div><strong>Sistema protegido</strong><small>Dados atualizados há 4 min</small></div></div><button className="profile" onClick={logout}><span className="avatar">F</span><span><strong>Flores</strong><small>Administrador</small></span><LogOut className="dots" size={16} /></button></div>
    </aside>
    <main className="main-content" id="inicio">
      <header className="topbar"><div><span className="eyebrow">SEGUNDA-FEIRA, 07 SET 2026</span><h1>Visão geral</h1><p>Bom dia, Flores. Aqui está a saúde da sua operação.</p></div><div className="top-actions"><span className="live-dot"><i /> Sistema online</span><button className="icon-button" aria-label="Notificações"><Bell size={18} /><b>3</b></button><button className="mobile-menu" aria-label="Abrir menu"><Menu size={20} /></button></div></header>
      {route === 'dashboard' ? <><div className="admin-notice"><div className="notice-icon"><ShieldCheck size={18} /></div><div><strong>Todos os sistemas operando normalmente</strong><span>Última sincronização hoje às 09:42</span></div><button aria-label="Fechar aviso"><X size={16} /></button></div><OfferGenerator csrf={csrf} />
      <section className="section-heading"><div><span className="section-kicker">RESUMO DO MÊS</span><h2>Indicadores principais</h2></div><button className="date-chip">Setembro 2026 <ChevronDown size={15} /></button></section>
      <section className="metrics-grid admin-metrics">{adminMetrics.map((metric) => <Metric key={metric.label} {...metric} />)}</section>
      <section className="charts-grid" id="receita"><article className="panel chart-panel"><div className="panel-heading"><div><h2>Crescimento de clientes</h2><p>Base ativa nos últimos 12 meses</p></div><strong className="chart-total">248 <small>clientes</small></strong></div><div className="line-chart"><div className="chart-y-labels"><span>300</span><span>200</span><span>100</span><span>0</span></div><div className="chart-plot"><div className="chart-grid-lines"><i /><i /><i /><i /></div><svg viewBox="0 0 600 180" preserveAspectRatio="none" aria-label="Crescimento de clientes"><polyline points="0,150 54,142 109,145 164,124 218,128 273,104 327,110 382,82 436,90 491,61 545,66 600,33" fill="none" stroke="currentColor" strokeWidth="3" /><circle cx="600" cy="33" r="5" fill="currentColor" /></svg><div className="chart-x-labels">{chartLabels.map((label) => <span key={label}>{label}</span>)}</div></div></div></article><article className="panel chart-panel"><div className="panel-heading"><div><h2>Receita mensal</h2><p>Receita bruta por mês</p></div><strong className="chart-total">R$ 42,8k <small>este mês</small></strong></div><div className="bar-chart">{chartBars.map((height, index) => <div className="bar-column" key={chartLabels[index]}><div className="bar" style={{ height: `${height}%` }} /><span>{chartLabels[index]}</span></div>)}</div></article></section>
      <section className="risk-grid"><article className="panel churn-panel"><div className="panel-heading"><div><span className="section-kicker">AÇÃO ANTECIPADA</span><h2>Risco de Churn</h2><p>Clientes que pedem atenção antes de cancelar.</p></div><div className="risk-score"><strong>12</strong><span>clientes</span></div></div><div className="risk-list"><div><span className="risk-dot orange" /><span>Não acessam há 14+ dias</span><strong>7</strong></div><div><span className="risk-dot yellow" /><span>Não geraram links este mês</span><strong>3</strong></div><div><span className="risk-dot coral" /><span>Sem vendas recentes</span><strong>2</strong></div></div><button className="text-button">Ver clientes em risco <ArrowRight size={15} /></button></article><article className="panel secondary-stats"><h2>Próximos movimentos</h2><div className="secondary-row"><span className="secondary-icon mint"><Check size={17} /></span><div><strong>214 clientes renovados</strong><small>+6,2% no mês anterior</small></div></div><div className="secondary-row"><span className="secondary-icon coral"><AlertTriangle size={17} /></span><div><strong>9 clientes inadimplentes</strong><small>R$ 1.240 em aberto</small></div></div><div className="secondary-row"><span className="secondary-icon gold"><TrendingUp size={17} /></span><div><strong>R$ 46.900 esperados</strong><small>Projeção para outubro</small></div></div></article></section>
      <section className="client-section" id="clientes"><div className="section-heading"><div><span className="section-kicker">BASE DE CLIENTES</span><h2>Clientes recentes</h2></div><button className="text-button">Ver todos <ArrowRight size={15} /></button></div><div className="client-table-wrap"><table><thead><tr><th>Cliente</th><th>Status</th><th>Último pagamento</th><th>Próxima renovação</th><th>Permanência</th><th>Receita gerada</th></tr></thead><tbody>{clients.map((client) => <tr key={client.name}><td><div className="client-name"><span className="client-avatar">{client.initials}</span><strong>{client.name}</strong></div></td><td><span className={`status-pill ${client.tone}`}><i />{client.status}</span></td><td>{client.paid}</td><td>{client.renewal}</td><td>{client.tenure}</td><td><strong>{client.revenue}</strong></td></tr>)}</tbody></table></div></section>
      </> : <ModuleView route={route} />}
      <footer id="logs"><span>Kopi · Dados demonstrativos do workspace</span><span><ShieldCheck size={13} /> Integrações conectadas · v1.0.0</span></footer>
    </main>
  </div>;
}