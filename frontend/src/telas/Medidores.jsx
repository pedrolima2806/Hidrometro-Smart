import { getMedidores, getUltimasLeituras } from '../api'
import { useCarregar } from '../componentes/useCarregar.jsx'
import { Carregando, Erro, Vazio } from '../componentes/Avisos.jsx'
import Selo from '../componentes/Selo.jsx'
import { estadoLeitura } from '../estadoLeitura.js'
import { formatarHora, formatarVazao } from '../formatar.js'

export default function Medidores() {
  const medidores = useCarregar(getMedidores)
  const leituras = useCarregar(getUltimasLeituras)

  if (medidores.carregando || leituras.carregando) {
    return <Carregando />
  }
  if (medidores.erro || leituras.erro) {
    return <Erro />
  }
  if (medidores.dados.length === 0) {
    return <Vazio mensagem="Nenhum medidor cadastrado." />
  }

  return (
    <section className="painel">
      <h2>Medidores</h2>
      <table className="tabela">
        <thead>
          <tr>
            <th>Medidor</th>
            <th>Local</th>
            <th className="num">Vazão (L/min)</th>
            <th>Última leitura</th>
            <th>Estado</th>
          </tr>
        </thead>
        <tbody>
          {medidores.dados.map((medidor) => {
            const leitura = leituras.dados.find((l) => l.medidorId === medidor.id)

            return (
              <tr key={medidor.id}>
                <td>
                  <span className="mono">{medidor.id}</span> {medidor.nome}
                </td>
                <td>{medidor.local}</td>
                <td className="num mono">{leitura ? formatarVazao(leitura.vazao_lpm) : '—'}</td>
                <td className="mono">{leitura ? formatarHora(leitura.horario) : '—'}</td>
                <td>
                  <Selo estado={estadoLeitura(leitura)} />
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </section>
  )
}