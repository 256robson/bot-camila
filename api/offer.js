export default async function handler(req, res) {
  // Configuração de CORS para aceitar requisições do seu frontend SaaS
  res.setHeader('Access-Control-Allow-Credentials', true);
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET,OPTIONS,PATCH,DELETE,POST');
  res.setHeader(
    'Access-Control-Allow-Headers',
    'X-CSRF-Token, X-Requested-With, Accept, Accept-Version, Content-Length, Content-MD5, Content-Type, Date, X-Api-Version'
  );

  if (req.method === 'OPTIONS') {
    res.status(200).end();
    return;
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Método não permitido. Utilize POST.' });
  }

  try {
    // req.body.url para manter compatibilidade com o frontend atual (`src/api.js`)
    const shortUrl = req.body.url || req.body.shortUrl;

    if (!shortUrl || !shortUrl.includes('meli.la')) {
      return res.status(400).json({ error: 'URL curta do Mercado Livre inválida ou ausente.' });
    }

    // PASSO 1: Resolver o link curto (meli.la) para a URL final do produto
    const responseRedirect = await fetch(shortUrl, {
      method: 'GET',
      redirect: 'follow',
    });

    const finalUrl = responseRedirect.url;
    
    // PASSO 2: Extrair o ID do produto (Ex: MLB123456789 ou MLB-123456789)
    const match = finalUrl.match(/MLB-?(\d+)/i);
    if (!match) {
      return res.status(400).json({ 
        error: 'Não foi possível extrair o ID do produto a partir da URL resolvida.',
        resolvedUrl: finalUrl 
      });
    }

    const itemId = `MLB${match[1]}`;

    // PASSO 3: Obter o Access Token via Client Credentials
    const clientId = process.env.ML_CLIENT_ID;
    const clientSecret = process.env.ML_CLIENT_SECRET;

    const tokenResponse = await fetch('https://api.mercadolibre.com/oauth/token', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: new URLSearchParams({
        grant_type: 'client_credentials',
        client_id: clientId,
        client_secret: clientSecret,
      }),
    });

    const tokenData = await tokenResponse.json();
    if (!tokenData.access_token) {
      throw new Error('Falha ao autenticar na API do Mercado Livre com Client Credentials.');
    }

    const accessToken = tokenData.access_token;

    // PASSO 4: Consultar os detalhes do produto na API oficial
    const itemResponse = await fetch(`https://api.mercadolibre.com/items/${itemId}`, {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    });

    if (!itemResponse.ok) {
      throw new Error(`Erro ao buscar o item ${itemId} na API do Mercado Livre.`);
    }

    const item = await itemResponse.json();

    // PASSO 5: Formatar a resposta e estruturar a copy persuasiva para WhatsApp
    const precoFormatado = new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: item.currency_id || 'BRL',
    }).format(item.price);

    const whatsappCopy = `🔥 *${item.title}*

💰 *Por apenas:* ${precoFormatado}
📦 *Condição:* Produto original com garantia!

👉 *Garanta o seu antes que acabe:*
🔗 ${finalUrl}`;

    // Retorno estruturado garantindo compatibilidade com o frontend atual em React (App.jsx / preview.html)
    return res.status(200).json({
      success: true,
      product: {
        id: item.id,
        title: item.title,
        current_price: item.price,
        formattedPrice: precoFormatado,
        image_url: item.thumbnail.replace('-I.jpg', '-O.jpg'), // Pega imagem melhor
        source_url: finalUrl,
        affiliate_url: finalUrl,
        available: true,
      },
      comparison: {
        previous_price: item.original_price || null,
        reduction_percent: item.original_price ? Math.round((1 - (item.price / item.original_price)) * 100) : null
      },
      promotion: {
        discount_percentage: item.original_price ? Math.round((1 - (item.price / item.original_price)) * 100) : null,
        savings_amount: item.original_price ? item.original_price - item.price : 0
      },
      publication: {
        text: whatsappCopy,
        image_url: item.thumbnail.replace('-I.jpg', '-O.jpg')
      }
    });

  } catch (error) {
    console.error('Erro no processamento da oferta:', error);
    return res.status(500).json({ 
      success: false, 
      error: 'Erro interno ao processar a oferta.',
      details: error.message 
    });
  }
}
