# Sistema de Ordens de Serviço

Sistema web para assistências técnicas e oficinas controlarem os consertos,
do recebimento do aparelho até a entrega.

## O que é

A equipe registra o cliente, o aparelho e o defeito, gerando uma **ordem de
serviço (OS)** com protocolo. O cliente acompanha o status pela internet, sem login.

**Funcionalidades**

- Cadastro de clientes, aparelhos, peças e serviços.
- OS com defeito, diagnóstico, técnico, prazo e status.
- Baixa e devolução automática de estoque.
- Total da OS calculado pelo sistema.
- Consulta pública por protocolo ou CPF.
- Painel com indicadores, gráficos, atrasos e faturamento do mês.

## Por que usar

- **Organização:** substitui papel e planilhas soltas, com o histórico de cada aparelho.
- **Menos ligações:** o cliente consulta o status sozinho.
- **Estoque confiável:** não permite usar mais peças do que existem.
- **Prazos visíveis:** as OS atrasadas aparecem em destaque.

## Como usar

1. Entre em `/login/` com um usuário da equipe.
2. Cadastre as peças e os serviços em **Peças e serviços**.
3. Em **Clientes**, cadastre o cliente. Em seguida o sistema pede o aparelho e abre a OS.
4. Na OS, adicione as peças e os serviços usados.
5. Atualize o status: Aberta, Em análise, Aguardando peça, Concluída ou Entregue.
6. O cliente consulta o andamento na página inicial (`/`).

## Tecnologias e motivos das escolhas

| O que usei | Por quê |
|---|---|
| Python e Django | Para aprender backend. Já traz ORM, autenticação, proteção CSRF e admin |
| SQLite | Não exige instalação no desenvolvimento |
| PostgreSQL (opção para produção) | Lida melhor com vários usuários ao mesmo tempo |
| Bootstrap 5 | Telas responsivas com pouco CSS |
| Chart.js | Gráficos do painel |
| WhiteNoise e Gunicorn | Arquivos estáticos e servidor em produção |

### Decisões de projeto

- **Tabela intermediária `ItemOS`:** guarda quantidade e preço de cada item na OS.
  O preço é copiado, então reajustes não alteram OS antigas.
- **Estoque em `services.py`, sem signals:** o fluxo fica explícito e testável.
  A transação garante que item e estoque sejam salvos juntos.
- **Protocolo aleatório:** mais difícil de adivinhar que um número sequencial.
- **Views em função e em classe:** funções para telas com lógica própria,
  classes para cadastros repetitivos.
- **Configuração por variáveis de ambiente:** senhas e chaves ficam fora do código.

### Limitações conhecidas

- A consulta por CPF mostra o status a quem souber o número.
- A consulta não limita o número de tentativas.

## Como rodar

Precisa de Python 3.10 ou superior. Na pasta do `manage.py`, no PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DJANGO_DEBUG="1"
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

No Linux ou macOS, ative com `source .venv/bin/activate` e use
`export DJANGO_DEBUG=1`. Depois acesse http://127.0.0.1:8000/login/.

Nas próximas vezes, basta ativar o ambiente, definir `DJANGO_DEBUG` e rodar
`python manage.py runserver`.

**Problemas comuns**

- Scripts desabilitados: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`
- `python` não reconhecido: use `py`.
- `KeyError: 'DJANGO_SECRET_KEY'`: faltou definir `DJANGO_DEBUG`.

## Testes

```
python manage.py test
```

## Produção

Defina `DJANGO_SECRET_KEY` e `DJANGO_ALLOWED_HOSTS`. Para PostgreSQL, defina
também `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` e `POSTGRES_HOST`.
Não defina `DJANGO_DEBUG`.
