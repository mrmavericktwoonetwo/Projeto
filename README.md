# Sistema de Gestão — Clínica Odontológica (Nobuyuki)

PRO3151 — Laboratório de Sistemas de Informação — **Grupo 4**

Arquitetura de 3 camadas conteinerizada com Docker:

- **frontend/** — interface em Streamlit (consome a API)
- **backend/** — API REST em FastAPI + SQLAlchemy
- **db** — banco PostgreSQL (definido no `docker-compose.yml`)

## Como rodar (recomendado: Docker)

Pré-requisito: Docker e Docker Compose instalados.

```bash
# 1. copie o exemplo de variáveis de ambiente
cp .env.example .env      # (o .env já vem preenchido neste projeto)

# 2. suba os três serviços
docker compose up --build
```

Depois de subir:

- Interface (Streamlit): http://localhost:8501
- API + documentação automática (Swagger): http://localhost:8000/docs
- Banco PostgreSQL: localhost:5432

**Login de teste:** `recepcao@nobuyuki.com` / senha `1234`
(também `helena@nobuyuki.com` e `miguel@nobuyuki.com`, mesma senha).

## Como funciona a integração

O frontend nunca fala direto com o banco. Ele chama o backend pelo nome do
serviço na rede interna do Docker (`http://backend:8000`), e o backend acessa o
PostgreSQL por `db:5432`. As credenciais vêm do arquivo `.env`.

## Endpoints principais (contrato da API)

| Método | Rota | Função |
|--------|------|--------|
| POST | `/auth/login` | Autentica funcionário |
| GET / POST | `/pacientes/` | Lista / cadastra pacientes |
| GET / PUT | `/pacientes/{id}` | Detalha / edita paciente |
| GET / POST | `/consultas/` | Lista / agenda consultas |
| PATCH | `/consultas/{id}` | Finaliza ou cancela consulta |
| GET | `/consultas/analise/faturamento-por-dentista` | Consulta analítica |

## Rodar o backend isolado (sem Docker, para desenvolvimento)

```bash
cd backend
pip install -r requirements.txt
# precisa de um PostgreSQL rodando; ajuste DATABASE_URL se necessário
uvicorn main:app --reload
```


## Estrutura da interface (frontend)

A interface é a **mesma das três guias do Ciclo 1** (Início, Pacientes, Agendas),
agora consumindo a API:

- `app.py` — telas e gráficos (Plotly), idênticos ao protótipo.
- `dados.py` — camada que converte o JSON da API para as estruturas que as telas
  usam (DataFrame de pacientes, lista de consultas, histórico e anexos).
- `api_client.py` — chamadas HTTP puras ao backend.

Os dados iniciais (10 pacientes, históricos e a agenda da semana) são carregados
pelo `init.sql` na primeira subida do banco, reproduzindo o conteúdo do Ciclo 1.
