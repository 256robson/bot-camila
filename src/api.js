const demoDashboard = {
  tenant: { name: 'Achadinhos do Robson' },
  period: { label: 'Hoje' },
  metrics: {
    links_shared: 17,
    offers_generated: 28,
    pending_approval: 8,
    best_discount: 42,
  },
  subscription: { status: 'active', days_remaining: 18, grace_hours_remaining: 0 },
};

export async function getDashboard() {
  const response = await fetch('/api/dashboard', { credentials: 'include' });
  if (response.ok) return response.json();
  if (import.meta.env.DEV && [404, 500, 502, 503].includes(response.status)) return demoDashboard;
  throw new Error('Não foi possível carregar os dados do dashboard.');
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, { credentials: 'include', ...options });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || 'Não foi possível concluir a operação.');
  return payload;
}

export async function getSession() {
  const response = await fetch('/api/session', { credentials: 'include' });
  if (response.status === 401) return { authenticated: false };
  if (!response.ok) throw new Error('Não foi possível verificar a sessão.');
  return response.json();
}

export async function login(email, password) {
  const csrf = await requestJson('/api/auth/csrf');
  return requestJson('/api/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ csrf: csrf.csrf, email, password }),
  });
}

export async function processOffer(url, csrf) {
  return requestJson('/api/offer', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ csrf, url }),
  });
}

export async function logout() {
  return requestJson('/api/logout', { method: 'POST' });
}