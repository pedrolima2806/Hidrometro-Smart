import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  ResponsiveContainer,
} from 'recharts'
import { getAlertas, getHistorico, getMedidores } from '../api'
import { useCarregar } from '../componentes/useCarregar.jsx'
import { Carregando, Erro, Vazio } from '../componentes/Avisos.jsx'
import Selo from '../componentes/Selo.jsx'
import { LIMITE_VAZAO_LPM, estadoLeitura } from '../estadoLeitura.js'
import { formatarHora, formatarVazao } from '../formatar.js'

const ATUALIZAR_A_CADA_MS = 10 * 1000
const MINUTO = 60 * 1000
const JANELA_MS = 2 * 60 * MINUTO
const MARCA_A_CADA_MS = 30 * MINUTO

// Uma cor por medidor, diferente das cores de estado para não confundir.
const CORES_LINHAS = ['#2dd4bf', '#60a5fa', '#c084fc', '#f472b6', '#a3e635', '#fbbf24']

function horaCurta(t) {
  return new Date(t).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
}

export default function AoVivo() {
  const medidores = useCarregar(getMedidores)
  const historico = useCarregar(getHistorico, ATUALIZAR_A_CADA_MS)
  const alertas = useCarregar(getAlertas, ATUALIZAR_A_CADA_MS)

  if (medidores.carregando || historico.carregando || alertas.carregando) {
    return <Carregando />
  }
  if (medidores.erro || historico.erro || alertas.erro) {
    return <Erro />
  }
  if (medidores.dados.length === 0) {
    return <Vazio mensagem="Nenhum medidor cadastrado." />
  }

  const agora = Date.now()
  const inicio = agora - JANELA_MS

  // Só as leituras das últimas 2 horas, da mais antiga para a mais nova.
  const leiturasJanela = historico.dados
    .map((l) => ({ ...l, t: new Date(l.horario).getTime() }))
    .filter((l) => l.t >= inicio)
    .sort((a, b) => a.t - b.t)

  //  Formato que o LineChart quer: um objeto por horário, uma chave por medidor.
  //  [{ t: 1734800000000, M01: 12.4, M02: 47.9 }, ...]
  const porHorario = new Map()
  for (const l of leiturasJanela) {
    if (!porHorario.has(l.t)) {
      porHorario.set(l.t, { t: l.t })
    }
    porHorario.get(l.t)[l.medidorId] = l.vazao_lpm
  }
  const pontos = [...porHorario.values()]

  // 3. Marcas do eixo X em horários redondos (de 30 em 30 min).
  const marcas = []
  for (
    let t = Math.ceil(inicio / MARCA_A_CADA_MS) * MARCA_A_CADA_MS;
    t <= agora;
    t += MARCA_A_CADA_MS
  ) {
    marcas.push(t)
  }

  // Dados de cada card: cor da linha, última leitura, estado e alerta.
  const cards = medidores.dados.map((medidor, i) => {
    const doMedidor = leiturasJanela.filter((l) => l.medidorId === medidor.id)
    const ultima = doMedidor[doMedidor.length - 1] // undefined se não houver

    return {
      ...medidor,
      cor: CORES_LINHAS[i % CORES_LINHAS.length],
      ultima,
      estado: estadoLeitura(ultima, agora),
      emAlerta: alertas.dados.some((a) => a.medidorId === medidor.id && a.fim === null),
    }
  })

  return (
    <div className="coluna">
      <section className="grafico-ao-vivo">
        <h2>Vazão nas últimas 2 horas (L/min)</h2>
        <div className="grafico">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={pontos} margin={{ top: 8, right: 16, bottom: 0, left: -16 }}>
              <CartesianGrid stroke="var(--borda)" strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="t"
                type="number"
                domain={[inicio, agora]}
                ticks={marcas}
                tickFormatter={horaCurta}
                stroke="var(--sutil)"
                tickLine={false}
              />
              <YAxis stroke="var(--sutil)" tickLine={false} axisLine={false} />
              <Tooltip
                labelFormatter={horaCurta}
                formatter={(valor, nome) => [`${formatarVazao(valor)} L/min`, nome]}
                contentStyle={{
                  background: 'var(--painel)',
                  border: '1px solid var(--borda)',
                  borderRadius: 8,
                }}
                labelStyle={{ color: 'var(--texto)', fontWeight: 600 }}
                cursor={{ stroke: 'var(--sutil)', strokeDasharray: '3 3' }}
              />
              <ReferenceLine y={LIMITE_VAZAO_LPM} stroke="var(--alerta)" strokeDasharray="6 4" />
              {cards.map((card) => (
                <Line
                  key={card.id}
                  dataKey={card.id}
                  name={card.nome}
                  stroke={card.cor}
                  strokeWidth={2}
                  dot={false}
                  connectNulls
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </section>

      <div className="cards">
        {cards.map((card) => (
          <article key={card.id} className={card.emAlerta ? 'card em-alerta' : 'card'}>
            <div className="card-topo">
              <strong>
                <span className="ponto-cor" style={{ background: card.cor }} />
                {card.nome}
              </strong>
              <span className="mono sutil">{card.id}</span>
            </div>
            <p className="card-valor mono">
              {card.ultima ? formatarVazao(card.ultima.vazao_lpm) : '—'}
              <span className="sutil"> L/min</span>
            </p>
            <div className="card-rodape">
              <Selo estado={card.estado} />
              <span className="mono sutil">
                {card.ultima ? formatarHora(card.ultima.horario) : 'sem leitura'}
              </span>
            </div>
          </article>
        ))}
      </div>
    </div>
  )
}