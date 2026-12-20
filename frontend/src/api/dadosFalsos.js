// Dados falsos no mesmo formato que o backend vai devolver.
// Os horários são relativos ao "agora" para os estados sempre funcionarem.

const MINUTO = 60 * 1000
const HORA = 60 * MINUTO

export const medidores = [
  { id: 'M01', nome: 'Bloco A', local: 'Torre 1 - subsolo' },
  { id: 'M02', nome: 'Bloco B', local: 'Torre 2 - subsolo' },
  { id: 'M03', nome: 'Piscina', local: 'Área de lazer' },
  { id: 'M04', nome: 'Jardim', local: 'Entrada principal' },
]

function haQuanto(agora, ms) {
  return new Date(agora - ms).toISOString()
}

export function gerarLeituras(agora = Date.now()) {
  return [
    // normal: leitura recente, vazão comum
    { medidorId: 'M01', horario: haQuanto(agora, 10 * 1000), vazao_lpm: 12.4, pulsos: 186, rpm: 93 },
    // anormal: leitura recente, vazão muito alta
    { medidorId: 'M02', horario: haQuanto(agora, 20 * 1000), vazao_lpm: 48.0, pulsos: 720, rpm: 360 },
    // antigo: última leitura há 5 minutos
    { medidorId: 'M03', horario: haQuanto(agora, 5 * MINUTO), vazao_lpm: 6.1, pulsos: 92, rpm: 46 },
    // sem sinal: última leitura há 30 minutos
    { medidorId: 'M04', horario: haQuanto(agora, 30 * MINUTO), vazao_lpm: 0, pulsos: 0, rpm: 0 },
  ]
}

export function gerarAlertas(agora = Date.now()) {
  return [
    {
      id: 1,
      medidorId: 'M02',
      tipo: 'fluxo-anormal',
      mensagem: 'Vazão acima do limite (48 L/min)',
      inicio: haQuanto(agora, 3 * MINUTO),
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