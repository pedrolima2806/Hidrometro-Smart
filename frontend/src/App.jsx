import { useEffect, useState } from 'react'
import { EVENTO_SESSAO_EXPIRADA, getEu, sair } from './api'
import { Carregando } from './componentes/Avisos.jsx'
import AoVivo from './telas/AoVivo.jsx'
import Medidores from './telas/Medidores.jsx'
import Alertas from './telas/Alertas.jsx'
import Login from './telas/Login.jsx'

const ABAS = [
  { id: 'ao-vivo', nome: 'Ao vivo' },
  { id: 'medidores', nome: 'Medidores' },
  { id: 'alertas', nome: 'Alertas' },
]

export default function App() {
  // undefined = ainda conferindo; null = ninguém logado; objeto = usuário logado
  const [usuario, setUsuario] = useState(undefined)
  const [abaAtual, setAbaAtual] = useState('ao-vivo')

  useEffect(() => {
    getEu().then(setUsuario).catch(() => setUsuario(null))

    const aoExpirar = () => setUsuario(null)
    window.addEventListener(EVENTO_SESSAO_EXPIRADA, aoExpirar)
    return () => window.removeEventListener(EVENTO_SESSAO_EXPIRADA, aoExpirar)
  }, [])

  async function aoSair() {
    await sair()
    setUsuario(null)
  }

  if (usuario === undefined) {
    return <Carregando />
  }
  if (usuario === null) {
    return <Login aoEntrar={setUsuario} />
  }

  return (
    <div className="app">
      <header className="topo">
        <h1>ApexVisão</h1>
        <nav className="abas">
          {ABAS.map((aba) => (
            <button
              key={aba.id}
              className={aba.id === abaAtual ? 'aba ativa' : 'aba'}
              onClick={() => setAbaAtual(aba.id)}
            >
              {aba.nome}
            </button>
          ))}
        </nav>
        <div className="conta">
          <span className="sutil">{usuario.nome}</span>
          <button className="aba" onClick={aoSair}>
            Sair
          </button>
        </div>
      </header>

      <main className="conteudo">
        {abaAtual === 'ao-vivo' && <AoVivo />}
        {abaAtual === 'medidores' && <Medidores />}
        {abaAtual === 'alertas' && <Alertas />}
      </main>
    </div>
  )
}
