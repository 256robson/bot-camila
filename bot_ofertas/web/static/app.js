const form = document.querySelector('#offer-form');
const preview = document.querySelector('#preview-section');
const toast = document.querySelector('#toast');
const loadingScreen = document.querySelector('#loading-screen');
const loadingTitle = document.querySelector('#loading-title');
const loadingMessage = document.querySelector('#loading-message');
const loadingProgressBar = document.querySelector('#loading-progress-bar');
const loadingSteps = document.querySelectorAll('.loading-step');
const showToast = (message) => { toast.textContent = message; toast.classList.add('show'); setTimeout(() => toast.classList.remove('show'), 2600); };
const loadingStages = [
	{ title: 'Abrindo sua central de ofertas', message: 'Reunindo os dados mais recentes para você.', progress: 34 },
	{ title: 'Checando conexões seguras', message: 'Validando o ambiente e preparando seus atalhos.', progress: 68 },
	{ title: 'Tudo pronto para começar', message: 'Sua central está pronta para encontrar a próxima oferta.', progress: 100 },
];
const setLoadingStage = (stageIndex) => {
	const stage = loadingStages[stageIndex];
	loadingTitle.textContent = stage.title;
	loadingMessage.textContent = stage.message;
	loadingProgressBar.style.width = `${stage.progress}%`;
	loadingSteps.forEach((step, index) => step.classList.toggle('active', index <= stageIndex));
};
const hideLoading = () => {
	loadingScreen.classList.remove('is-visible');
	loadingScreen.setAttribute('aria-hidden', 'true');
};
const runInitialLoading = () => {
	setLoadingStage(0);
	setTimeout(() => setLoadingStage(1), 420);
	setTimeout(() => setLoadingStage(2), 840);
	setTimeout(hideLoading, 1200);
};
const runOfferLoading = (onComplete) => {
	loadingScreen.classList.add('is-visible');
	loadingScreen.removeAttribute('aria-hidden');
	setLoadingStage(1);
	setTimeout(() => setLoadingStage(2), 260);
	setTimeout(() => { hideLoading(); onComplete(); }, 620);
};
runInitialLoading();
document.querySelectorAll('[data-cpf-input]').forEach((input) => {
	input.addEventListener('input', () => {
		const digits = input.value.replace(/\D/g, '').slice(0, 11);
		const groups = [digits.slice(0, 3), digits.slice(3, 6), digits.slice(6, 9), digits.slice(9, 11)].filter(Boolean);
		input.value = groups.join('.');
	});
});
form.addEventListener('submit', (event) => { event.preventDefault(); const button = document.querySelector('#generate-button'); button.disabled = true; button.innerHTML = 'Validando <span>...</span>'; runOfferLoading(() => { button.disabled = false; button.innerHTML = 'Gerar prévia <span>→</span>'; preview.hidden = false; preview.scrollIntoView({behavior:'smooth', block:'start'}); showToast('Oferta validada e prévia gerada.'); }); });
document.querySelector('#copy-button').addEventListener('click', async () => { const text = document.querySelector('#publication-text').innerText; try { await navigator.clipboard.writeText(text); showToast('Texto copiado para a área de transferência.'); } catch { showToast('Selecione e copie o texto da prévia.'); } });
document.querySelector('#approve-button').addEventListener('click', () => { document.querySelector('.status-pill').textContent = 'Aprovada'; document.querySelector('.status-pill').classList.remove('review'); document.querySelector('.status-pill').style.cssText = 'background:#dff3ec;color:#087c73'; document.querySelector('#telegram-message').textContent = 'Aprovada. Pronta para envio seguro.'; showToast('Oferta aprovada para o Telegram.'); });
document.querySelector('#discard-button').addEventListener('click', () => { preview.hidden = true; showToast('Prévia descartada.'); });
document.querySelector('#edit-affiliate').addEventListener('click', () => showToast('A edição será protegida pela sessão do usuário.'));
