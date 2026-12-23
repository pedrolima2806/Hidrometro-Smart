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

// Avisa o App quando o backend responde 401 (sessão expirada): ele volta para a tela de login.
export const EVENTO_SESSAO_EXPIRADA = 'apex:sessao-expirada'

async function buscar(caminho, opcoes = {}) {
  const resposta = await fetch(caminho, opcoes)
  if (resposta.status === 401) {
    window.dispatchEvent(new Event(EVENTO_SESSAO_EXPIRADA))
    throw new Error('Sessão expirada')
  }
  if (!resposta.ok) {
    throw new Error(`Erro ${resposta.status} ao buscar ${caminho}`)
  }
  return resposta.status === 204 ? null : resposta.json()
}

// ---------- Login ----------

const USUARIO_FALSO = { id: 0, email: 'teste@exemplo.com', nome: 'Usuário de teste' }

// Quem está logado agora, ou null se ninguém.
export async function getEu() {
  if (USAR_DADOS_FALSOS) {
    return USUARIO_FALSO
  }
  const resposta = await fetch('/api/eu')
  return resposta.ok ? resposta.json() : null
}

export async function entrar(email, senha) {
  const resposta = await fetch('/api/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, senha }),
  })
  if (resposta.status === 401) {
    throw new Error('E-mail ou senha incorretos.')
  }
  if (!resposta.ok) {
    throw new Error('Não foi possível entrar. Tente de novo.')
  }
  return resposta.json()
}

export async function sair() {
  if (!USAR_DADOS_FALSOS) {
    await fetch('/api/logout', { method: 'POST' })
  }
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
