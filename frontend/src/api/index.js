// Porta de entrada de dados do site.
// Por padrão busca no backend (/api/...). Para usar os dados falsos, abra o site com
// ?dados=falsos. Para testar os avisos: ?simular=erro ou ?simular=vazio.

import { medidores, gerarHistorico, gerarLeituras, gerarAlertas } from './dadosFalsos.js'

const PARAMETROS =
  typeof window !== 'undefined' ? new URLSearchParams(window.location.search) : new URLSearchParams()
const SIMULAR = PARAMETROS.get('simular')
const USAR_DADOS_FALSOS = PARAMETROS.get('dados') === 'falsos' || SIMULAR !== null

const ATRASO_MS = 400

// ---------- Dados falsos (sem backend) ----------

function simularRede(dados) {
  return new Promise((resolve, reject) => {
    setTimeout(() => {
      if (SIMULAR === 'erro') {
        reject(new Error('Falha de rede simulada'))
      } else if (SIMULAR === 'vazio') {
        resolve([])
      } else {
        resolve(dados)
      }
    }, ATRASO_MS)
  })
}

// ---------- Backend de verdade ----------

async function buscar(caminho) {
  const resposta = await fetch(caminho)
  if (!resposta.ok) {
    throw new Error(`Erro ${resposta.status} ao buscar ${caminho}`)
  }
  return resposta.json()
}

// ---------- Funções usadas pelas telas ----------

export function getMedidores() {
  return USAR_DADOS_FALSOS ? simularRede(medidores) : buscar('/api/medidores')
}

export function getUltimasLeituras() {
  return USAR_DADOS_FALSOS ? simularRede(gerarLeituras()) : buscar('/api/leituras/ultimas')
}

export function getAlertas() {
  return USAR_DADOS_FALSOS ? simularRede(gerarAlertas()) : buscar('/api/alertas')
}

export function getHistorico() {
  return USAR_DADOS_FALSOS ? simularRede(gerarHistorico()) : buscar('/api/leituras?minutos=120')
}
