// Dados falsos no mesmo formato que o backend vai devolver.
// Os horários são relativos ao "agora" para os estados sempre funcionarem.

const MINUTO = 60 * 1000
const HORA = 60 * MINUTO
const INTERVALO_ENVIO_MS = MINUTO // a ESP falsa "envia" uma leitura por minuto

export const medidores = [
  { id: 'M01', nome: 'Bloco A', local: 'Torre 1 - subsolo' },
  { id: 'M02', nome: 'Bloco B', local: 'Torre 2 - subsolo' },
  { id: 'M03', nome: 'Piscina', local: 'Área de lazer' },
  { id: 'M04', nome: 'Jardim', local: 'Entrada principal' },
]

// Como cada medidor falso se comporta.
// parouHa: há quanto tempo parou de enviar (0 = ainda envia).
// picoHa: há quanto tempo começou um pico de vazão (só o M02).
const PERFIS = {
  M01: { base: 12, variacao: 3, fase: 0, parouHa: 0 },
  M02: { base: 14, variacao: 4, fase: 1, parouHa: 0, picoHa: 10 * MINUTO, pico: 48 },
  M03: { base: 6, variacao: 1.5, fase: 2, parouHa: 5 * MINUTO },
  M04: { base: 8, variacao: 2, fase: 3, parouHa: 30 * MINUTO },
}

function haQuanto(agora, ms) {
  return new Date(agora - ms).toISOString()
}

function vazaoEm(perfil, t, agora) {
  let vazao = perfil.base + perfil.variacao * Math.sin(t / (20 * MINUTO) + perfil.fase)
  if (perfil.pico && agora - t <= perfil.picoHa) {
    vazao = perfil.pico + Math.sin(t / MINUTO)
  }
  return Math.round(vazao * 10) / 10
}

export function gerarHistorico(agora = Date.now(), janelaMs = 2 * HORA) {
  const ultimoEnvio = Math.floor(agora / INTERVALO_ENVIO_MS) * INTERVALO_ENVIO_MS
  const leituras = []

  for (const [medidorId, perfil] of Object.entries(PERFIS)) {
    for (let t = ultimoEnvio - janelaMs; t <= ultimoEnvio; t += INTERVALO_ENVIO_MS) {
      if (agora - t < perfil.parouHa) {
        continue // medidor já tinha parado de enviar nesse horário
      }
      const vazao = vazaoEm(perfil, t, agora)
      leituras.push({
        medidorId,
        horario: new Date(t).toISOString(),
        vazao_lpm: vazao,
        rpm: Math.round(vazao * 7.5), // valores fictícios
        pulsos: Math.round(vazao * 15), // 2 ímãs = 2 pulsos por volta
      })
    }
  }

  return leituras
}

export function gerarLeituras(agora = Date.now()) {
  const ultimas = new Map()
  for (const leitura of gerarHistorico(agora)) {
    ultimas.set(leitura.medidorId, leitura) // o histórico vem em ordem, a última vence
  }
  return [...ultimas.values()]
}

export function gerarAlertas(agora = Date.now()) {
  return [
    {
      id: 1,
      medidorId: 'M02',
      tipo: 'fluxo-anormal',
      mensagem: 'Vazão acima do limite (48 L/min)',
      inicio: haQuanto(agora, 10 * MINUTO),
      fim: null, // em andamento
    },
    {
      id: 2,
      medidorId: 'M04',
      tipo: 'sem-sinal',
      mensagem: 'Sem leituras há mais de 10 minutos',
      inicio: haQuanto(agora, 20 * MINUTO),
      fim: null,
    },
    {
      id: 3,
      medidorId: 'M01',
      tipo: 'fluxo-anormal',
      mensagem: 'Vazão acima do limite (35 L/min)',
      inicio: haQuanto(agora, 26 * HORA),
      fim: haQuanto(agora, 25 * HORA), // encerrado
    },
  ]
}