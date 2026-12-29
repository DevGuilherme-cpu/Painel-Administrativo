# Áurea: painel administrativo de loja de roupas

Painel para a equipe de uma loja de roupas acompanhar vendas, controlar estoque por tamanho e cor, e cuidar de pedidos e clientes. Projeto de portfólio: a loja e todos os dados são fictícios.

## Funcionalidades

- **Acesso só para a equipe:** toda página nova já nasce protegida por um middleware. Login com limite de tentativas contra força bruta; a própria equipe cadastra novos membros dentro do painel.
- **Visão geral:** vendas e pedidos dos últimos 30 dias, produtos, estoque baixo, gráfico por dia e últimos pedidos.
- **Produtos:** busca, filtros, cadastro e edição com várias variações (tamanho, cor e estoque) e exclusão com confirmação.
- **Pedidos:** busca, filtro por status, detalhe e avanço de status. Cancelar devolve os itens ao estoque.
- **Clientes:** busca, total comprado e histórico de compras.
- **Celular:** o menu vira um botão e as tabelas viram cartões.

## Tecnologias

Python 3.13, Django 5.2, PostgreSQL 17, HTML, CSS, JavaScript, Chart.js, Docker, Gunicorn e Nginx.

## Como rodar

Com o Docker, você não precisa instalar mais nada. Se preferir um ambiente virtual, veja [Sem Docker](#sem-docker).

1. Copie `.env.example` para `.env` e troque `SECRET_KEY` e `POSTGRES_PASSWORD`. Para gerar um valor aleatório:

   ```bash
   docker run --rm python:3.13-slim python -c "import secrets; print(secrets.token_urlsafe(50))"
   ```

2. Suba o projeto, crie as tabelas, os dados fictícios e o seu usuário:

   ```bash
   docker compose up -d --build
   docker compose exec web python manage.py migrate
   docker compose exec web python manage.py popular_banco
   docker compose exec web python manage.py createsuperuser
   ```

3. Abra <http://localhost:8000>.

Para dar acesso a outra pessoa, use **Equipe › Nova conta** no menu do painel (ou crie o usuário em `/admin/` e marque **Membro da equipe**).

### Sem Docker

Precisa do Python 3.13 e do PostgreSQL 17. Os comandos são para o PowerShell.

1. No PostgreSQL, como administrador, crie um usuário e um banco só para o painel. O usuário não deve ser superusuário; `CREATEDB` serve apenas para rodar os testes.

   ```sql
   CREATE ROLE loja LOGIN CREATEDB PASSWORD 'sua-senha';
   CREATE DATABASE loja OWNER loja;
   REVOKE ALL ON DATABASE loja FROM PUBLIC;
   ```

2. Copie `.env.example` para `.env` e preencha com esses dados.
3. Crie o ambiente virtual e abra o painel:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py popular_banco
   python manage.py createsuperuser
   python manage.py runserver
   ```

O banco do Docker e o da máquina são separados: contas e dados de um não aparecem no outro.

## Testes

```bash
docker compose exec web python manage.py test --parallel 4
```

No ambiente virtual: `python manage.py test`.

## Organização

```
config/                  configurações e rotas principais
loja/
  models.py              tabelas e regras de estoque, preço e status
  forms.py               formulários e filtros
  middleware.py          exige login da equipe em todas as páginas
  views/                 um arquivo por funcionalidade
  tests/                 um arquivo por funcionalidade
  management/commands/   popular_banco (dados fictícios)
templates/               uma pasta por funcionalidade, mais componentes/
static/                  uma pasta por funcionalidade, com css/ e js/ separados
nginx/                   configuração do servidor web
compose.yaml             desenvolvimento
compose.prod.yaml        produção
```

## Decisões do projeto

- **O preço da venda fica no item do pedido.** Reajustar um produto não altera pedidos antigos.
- **O estoque fica na variação** e é verificado e baixado em um único `UPDATE`. Assim, duas vendas simultâneas não levam a mesma peça.
- **Produto vendido não pode ser excluído,** para preservar o histórico.
- **"Vendas" soma pedidos pagos, enviados e entregues.** Pendentes e cancelados ficam de fora.

## Segurança

- **Rotas e dados** exigem login da equipe (`is_staff`) por um middleware; CSRF em todos os envios; mudança de status só por `POST`.
- **Força bruta:** 5 logins errados por usuário e IP bloqueiam novas tentativas por 15 minutos (`TentativaLogin`), além do limite por IP do Nginx.
- **SQL injection:** todo acesso ao banco passa pelo ORM (consultas parametrizadas); buscas usam `icontains`, que escapa o texto.
- **XSS/clickjacking:** templates com escape automático, CSP restrita e `X-Frame-Options: DENY`.
- **Em produção** (`HTTPS=1`): redirecionamento forçado para HTTPS, HSTS de 1 ano e cookies `Secure`. `manage.py check --deploy` passa sem avisos.

## Publicação

`compose.prod.yaml` roda o Gunicorn atrás do Nginx, com banco próprio e `DEBUG` desligado. As migrações rodam ao iniciar.

```bash
docker compose -f compose.prod.yaml up -d --build
docker compose -f compose.prod.yaml exec web python manage.py createsuperuser
```

O site abre em <http://localhost:8080>, só na própria máquina. Em um servidor:

1. No `.env`, use senhas novas, coloque o domínio em `ALLOWED_HOSTS` e defina `HTTPS=1`.
2. Coloque na frente um serviço que cuide do HTTPS e encaminhe para `127.0.0.1:8080`, enviando o cabeçalho `X-Forwarded-Proto`. Com o [Caddy](https://caddyserver.com), que obtém o certificado sozinho, basta:

   ```
   painel.seudominio.com {
       reverse_proxy 127.0.0.1:8080
   }
   ```

Para guardar uma cópia do banco:

```bash
docker compose -f compose.prod.yaml exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > backup.sql
```
