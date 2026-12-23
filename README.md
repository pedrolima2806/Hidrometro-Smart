# Hidrometro-Smart

Projeto da IMEJr de fabricação de um hidrômetro inteligente que se conecta à internet, enviando dados de fluxo d'água para um servidor com processamento em backend Python e exibição em site React.

## Estrutura

```
frontend/   site em React + Vite (M7)
backend/    API em Python (M9, em construção)
```

## Frontend

Requisitos: Node.js 20 ou mais recente.

```bash
cd frontend
npm install      # só na primeira vez ou quando o package.json mudar
npm run dev      # site em http://localhost:5173
npm run build    # gera a versão final em frontend/dist
```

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

Os limites ficam em `frontend/src/estadoLeitura.js`.

### Dados

Por enquanto o site usa dados falsos (`frontend/src/api/dadosFalsos.js`). As telas só pegam dados de `frontend/src/api/index.js`. No M8, essas funções passam a chamar o backend, sem mudar as telas.

Para testar os avisos de erro e de lista vazia:

- `http://localhost:5173/?simular=erro`
- `http://localhost:5173/?simular=vazio`