// Regra que decide o estado de uma leitura.
// Ajustar os limites quando devidamente definidos

const MINUTO = 60 * 1000

export const LIMITE_ANTIGO_MS = 2 * MINUTO      // acima: "Dado antigo"
export const LIMITE_SEM_SINAL_MS = 10 * MINUTO  // acima: "Sem sinal"
export const LIMITE_VAZAO_LPM = 30              // acima: "Fluxo anormal"

export const ESTADOS = {
  normal: { rotulo: 'Normal', cor: 'var(--ok)' },
  antigo: { rotulo: 'Dado antigo', cor: 'var(--antigo)' },
  'sem-sinal': { rotulo: 'Sem sinal', cor: 'var(--sem-sinal)' },
  anormal: { rotulo: 'Fluxo anormal', cor: 'var(--alerta)' },
}

export function estadoLeitura(leitura, agora = Date.now()) {
  if (!leitura) {
    return 'sem-sinal'
  }

  const idade = agora - new Date(leitura.horario).getTime()

  if (idade > LIMITE_SEM_SINAL_MS) {
    return 'sem-sinal'
  }
  if (idade > LIMITE_ANTIGO_MS) {
    return 'antigo'
  }
  if (leitura.vazao_lpm > LIMITE_VAZAO_LPM) {
    return 'anormal'
  }
  return 'normal'
}