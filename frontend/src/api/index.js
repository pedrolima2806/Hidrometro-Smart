// Porta de entrada de dados do site.

import { medidores, gerarLeituras, gerarAlertas } from './dadosFalsos.js'

const ATRASO_MS = 400

function simularRede(dados) {
  return new Promise((resolve) => {
    setTimeout(() => resolve(dados), ATRASO_MS)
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