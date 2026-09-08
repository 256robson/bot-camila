# Teste local do Bot de Ofertas

Este ambiente e para os primeiros testes domesticos. Ele nao deve ser exposto diretamente a internet.

## 1. Configurar chaves locais

No PowerShell, gere duas chaves temporarias para este banco local:

```powershell
$env:BOT_CPF_ENCRYPTION_KEY = (1..32 | ForEach-Object { '{0:x2}' -f (Get-Random -Maximum 256) }) -join ''
$env:BOT_CPF_HASH_KEY = (1..32 | ForEach-Object { '{0:x2}' -f (Get-Random -Maximum 256) }) -join ''
$env:BOT_AFFILIATE_CODE = 'seu-codigo-de-teste'
$env:BOT_DATABASE = 'bot_ofertas.local.sqlite3'
```

Guarde essas chaves enquanto o banco estiver sendo usado. Se elas forem perdidas, os CPFs cifrados nao poderao ser lidos.

## 2. Criar o primeiro Administrador

```powershell
python create_admin.py
```

Informe nome, CPF, e-mail, senha e as datas de acesso. O CPF precisa passar apenas pela validacao local dos digitos verificadores.

## 3. Iniciar o backend local

Em outro terminal, mantendo as mesmas variaveis:

```powershell
python run_local.py
```

Mantenha esse terminal aberto enquanto usar o sistema. Se ele for encerrado, `127.0.0.1:8000` deixara de responder.

Abra [http://127.0.0.1:8000/login](http://127.0.0.1:8000/login).

O backend processa links reais do Mercado Livre quando a pagina estiver acessivel. O envio Telegram nao e ativado por este servidor local.

## 4. Interface visual demonstrativa

Para visualizar o painel demonstrativo separado:

```powershell
python -m http.server 4173 --directory bot_ofertas/web/static
```

Abra [http://127.0.0.1:4173](http://127.0.0.1:4173).

Essa tela ainda usa dados demonstrativos e nao deve ser confundida com a interface autenticada do backend.
