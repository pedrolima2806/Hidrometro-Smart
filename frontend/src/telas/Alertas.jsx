import { getAlertas, getMedidores } from '../api'
import { useCarregar } from '../componentes/useCarregar.jsx'
import { Carregando, Erro, Vazio } from '../componentes/Avisos.jsx'
import { formatarDataHora, formatarDuracao } from '../formatar.js'

export default function Alertas() {
  const alertas = useCarregar(getAlertas)
  const medidores = useCarregar(getMedidores)

  if (alertas.carregando || medidores.carregando) {
    return <Carregando />
  }
  if (alertas.erro || medidores.erro) {
    return <Erro />
  }

  function nomeDoMedidor(id) {
    const medidor = medidores.dados.find((m) => m.id === id)
    return medidor ? medidor.nome : id
  }

  const maisRecentePrimeiro = [...alertas.dados].sort(
    (a, b) => new Date(b.inicio) - new Date(a.inicio),
  )
  const emAndamento = maisRecentePrimeiro.filter((a) => a.fim === null)
  const encerrados = maisRecentePrimeiro.filter((a) => a.fim !== null)

  return (
    <div className="coluna">
      <ListaAlertas
        titulo="Em andamento"
        alertas={emAndamento}
        nomeDoMedidor={nomeDoMedidor}
        mensagemVazia="Nenhum alerta em andamento."
      />
      <ListaAlertas
        titulo="Encerrados"
        alertas={encerrados}
        nomeDoMedidor={nomeDoMedidor}
        mensagemVazia="Nenhum alerta encerrado."
      />
    </div>
  )
}

function ListaAlertas({ titulo, alertas, nomeDoMedidor, mensagemVazia }) {
  return (
    <section className="painel">
      <h2>
        {titulo} <span className="contador">{alertas.length}</span>
      </h2>

      {alertas.length === 0 ? (
        <Vazio mensagem={mensagemVazia} />
      ) : (
        <ul className="lista-alertas">
          {alertas.map((alerta) => {
            const fim = alerta.fim ? new Date(alerta.fim) : new Date()
            const duracao = fim - new Date(alerta.inicio)

            return (
              <li key={alerta.id} className={alerta.fim ? 'alerta' : 'alerta ativo'}>
                <div className="alerta-topo">
                  <strong>{nomeDoMedidor(alerta.medidorId)}</strong>
                  <span className="mono sutil">{alerta.medidorId}</span>
                </div>
                <p className="alerta-mensagem">{alerta.mensagem}</p>
                <p className="alerta-tempo mono sutil">
                  {formatarDataHora(alerta.inicio)}
                  {alerta.fim ? ` → ${formatarDataHora(alerta.fim)}` : ' → agora'}
                  {' · '}
                  {formatarDuracao(duracao)}
                </p>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}