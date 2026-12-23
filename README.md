# Hidrometro-Smart

Projeto da IMEJr de fabricação de um hidrômetro inteligente que se conecta à internet, enviando dados de fluxo d'água para um servidor com processamento em backend Python e exibição em site React.

## Estrutura

```
frontend/   site em React + Vite (M7)
backend/    API em Python com FastAPI (M8/M9), banco SQLite (M10/M11) e simulador de ESP32
```

## Como rodar tudo (3 terminais)

```bash
# 1. Backend
cd backend
source .venv/bin/activate
uvicorn main:app --reload        # API em http://127.0.0.1:8000 (documentação em /docs)

# 2. Simulador (finge ser as ESP32 enquanto o protótipo não está pronto)
cd backend
source .venv/bin/activate
python simulador.py              # 2 h de histórico + 1 leitura por minuto

# 3. Site
cd frontend
npm run dev                      # http://localhost:5173
```

## Backend

Requisitos: Python 3.11 ou mais recente.

```bash
cd backend
python -m venv .venv             # só na primeira vez
source .venv/bin/activate        # em todo terminal novo
pip install -r requirements.txt  # só na primeira vez ou quando o requirements.txt mudar
```

### Rotas

| Método | Rota | Quem usa | O que faz |
|---|---|---|---|
| POST | `/api/leituras` | ESP32 | Recebe uma leitura ou um lote (até 30) |
| GET | `/api/medidores` | Site | Lista os medidores |
| GET | `/api/leituras?minutos=120` | Site | Histórico (padrão: últimas 2 h) |
| GET | `/api/leituras/ultimas` | Site | Última leitura de cada medidor |
| GET | `/api/alertas` | Site | Alertas em andamento e encerrados |
| GET | `/api/health_check` | Monitoramento | Diz se o backend está no ar |

A vazão é calculada no backend: `pulsos / ppv × litros_por_volta / minutos`. O valor de `litros_por_volta` de cada medidor ainda é provisório (0,13) e deve vir da calibração da hélice (M1).

### Banco de dados

Os dados ficam num banco SQLite, no arquivo `backend/apexvisao.db`. Ele é criado sozinho na primeira vez que o backend roda, a partir do `backend/schema.sql` (tabelas `locais`, `medidores`, `leituras` e `alertas`, com os 4 medidores já cadastrados). O arquivo não vai para o git.

- **Começar do zero**: pare o backend e apague o `backend/apexvisao.db`.
- **Outro arquivo de banco**: `APEX_BANCO=/caminho/dados.db uvicorn main:app`.
- **Mudar a calibração ou cadastrar medidores**: o `schema.sql` só insere o que ainda não existe, então num banco que já existe use SQL direto, por exemplo `UPDATE medidores SET litros_por_volta = 0.15 WHERE id = 'M01';`.

Os testes usam um banco em memória, separado, e não mexem no `apexvisao.db`.

### Simulador

```bash
python simulador.py                 # 2 h de histórico + 1 leitura por minuto
python simulador.py --sem-historico # só as leituras ao vivo
python simulador.py --intervalo 10  # envia a cada 10 s (teste rápido)
```

M01 e M03 ficam normais, M02 tem picos acima do limite a cada 30 min e M04 parou de enviar há 30 min.

### Testes

```bash
cd backend
source .venv/bin/activate
pytest -v
```

Rode antes de cada commit no backend.

## Frontend

Requisitos: Node.js 20 ou mais recente.

```bash
cd frontend
npm install      # só na primeira vez ou quando o package.json mudar
npm run dev      # site em http://localhost:5173
npm run build    # gera a versão final em frontend/dist
```

Em desenvolvimento, o Vite repassa tudo que começa com `/api` para o backend em `http://127.0.0.1:8000`.

### Telas

- **Ao vivo**: vazão das últimas 2 horas em linhas, um card por medidor com o estado atual e borda laranja quando há alerta em andamento. Atualiza a cada 10 s.
- **Medidores**: tabela com a última leitura e o estado de cada medidor.
- **Alertas**: alertas em andamento e encerrados.

### Estados da leitura

| Estado | Regra |
|---|---|
| Normal | Leitura com menos de 2 min e vazão até 30 L/min |
| Fluxo anormal | Leitura recente com vazão acima de 30 L/min |
| Dado antigo | Última leitura entre 2 e 10 min atrás |
| Sem sinal | Nenhuma leitura há mais de 10 min |

Os limites ficam em `frontend/src/estadoLeitura.js` e `backend/processamento.py` (devem ser iguais).

### Dados

O site busca os dados no backend. As telas só pegam dados de `frontend/src/api/index.js`.

Para usar o site sem backend ou testar os avisos:

- `http://localhost:5173/?dados=falsos`: dados falsos (`frontend/src/api/dadosFalsos.js`)
- `http://localhost:5173/?simular=erro`: aviso de erro
- `http://localhost:5173/?simular=vazio`: aviso de lista vazia
