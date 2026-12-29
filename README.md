# Sistema de Ordens de Serviço

Sistema para assistência técnica, em Python, Django e Bootstrap 5.

## 1. O que instalar

- Python 3.10 ou superior (python.org). No Windows, marque **Add Python to PATH**.
- VS Code (opcional).

Confira no terminal: `python --version`

## 2. Primeira vez (Windows, PowerShell)

No VS Code: *Terminal > New Terminal*. Entre na pasta que contém o arquivo
`manage.py` (confira com `dir`; se preciso, `cd sistema_os`).

Rode um comando por vez:

```powershell
python -m venv .venv                 # cria o ambiente isolado
.venv\Scripts\Activate.ps1           # ativa (aparece (.venv) no terminal)
pip install -r requirements.txt      # instala as dependências
$env:DJANGO_DEBUG="1"                # modo de desenvolvimento
python manage.py migrate             # cria as tabelas
python manage.py createsuperuser     # cria seu usuário (a senha não aparece)
python manage.py runserver           # liga o sistema
```

### Linux ou macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## 3. Nas próximas vezes (Windows)

```powershell
.venv\Scripts\Activate.ps1
$env:DJANGO_DEBUG="1"
python manage.py runserver
```

Para desligar: `Ctrl+C`.

## 4. Endereços

| Endereço | Para quê |
|---|---|
| http://127.0.0.1:8000/ | Cliente consulta a OS, sem login |
| http://127.0.0.1:8000/login/ | Entrada da equipe |
| http://127.0.0.1:8000/dashboard/ | Painel |
| http://127.0.0.1:8000/admin/ | Usuários e configurações |

## 5. Como abrir uma OS

1. Entre em `/login/` com o usuário criado.
2. **Clientes > + Novo cliente** e salve. O CPF precisa ser válido.
3. A tela de aparelho abre em seguida. Preencha e salve.
4. A tela da OS abre com o aparelho selecionado. Informe defeito, técnico e prazo.
5. Na OS, adicione peças e serviços (o estoque baixa sozinho).
6. Use **Editar / mudar status** até a entrega.

Cliente já cadastrado: **Ordens de Serviço > + Nova OS**.
Cadastre antes as peças em **Peças e serviços**.

Para ter outros técnicos, crie usuários em `/admin/` marcando **Membro da equipe**.

## 6. Problemas comuns

- **Execução de scripts desabilitada:** `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`
- **python não reconhecido:** use `py` no lugar de `python`.
- **can't open file manage.py:** você está na pasta errada; use `cd`.
- **KeyError: 'DJANGO_SECRET_KEY':** faltou `$env:DJANGO_DEBUG="1"`.
- **no such column:** rode `python manage.py migrate`.

## 7. Testes

```
python manage.py test
```

## 8. Produção (Linux)

Defina `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `POSTGRES_DB`,
`POSTGRES_USER`, `POSTGRES_PASSWORD` e `POSTGRES_HOST`. Não defina `DJANGO_DEBUG`.

```bash
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi
```
