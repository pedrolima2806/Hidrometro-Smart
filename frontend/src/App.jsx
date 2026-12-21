import { useState } from 'react'
import Medidores from './telas/Medidores.jsx'
import Alertas from './telas/Alertas.jsx'
import AoVivo from './telas/AoVivo.jsx'

const ABAS = [
  { id: 'ao-vivo', nome: 'Ao vivo' },
  { id: 'medidores', nome: 'Medidores' },
  { id: 'alertas', nome: 'Alertas' },
]

export default function App() {
  const [abaAtual, setAbaAtual] = useState('ao-vivo')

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
      </header>

      <main className="conteudo">
        {abaAtual === 'ao-vivo' && <AoVivo />}
        {abaAtual === 'medidores' && <Medidores />}
        {abaAtual === 'alertas' && <Alertas />}
      </main>
    </div>
  )
}