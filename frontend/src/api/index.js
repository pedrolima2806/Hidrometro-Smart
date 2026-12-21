// Porta de entrada de dados do site.

import { medidores, gerarHistorico, gerarLeituras, gerarAlertas } from './dadosFalsos.js'

const ATRASO_MS = 400

const SIMULAR =
  typeof window !== 'undefined' ? new URLSearchParams(window.location.search).get('simular') : null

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

export function getMedidores() {
  return simularRede(medidores)
}

export function getUltimasLeituras() {
  return simularRede(gerarLeituras())
}

export function getAlertas() {
  return simularRede(gerarAlertas())
}

export function getHistorico() {
  return simularRede(gerarHistorico())
}