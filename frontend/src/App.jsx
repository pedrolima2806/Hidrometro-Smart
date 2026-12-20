import { useState } from 'react'
import Selo from './componentes/Selo.jsx'
import { Carregando, Erro, Vazio } from './componentes/Avisos.jsx'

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
        {abaAtual === 'ao-vivo' && <p>Tela Ao vivo</p>}
        {abaAtual === 'medidores' && (
        <>
            <Selo estado="normal" /> <Selo estado="antigo" /> <Selo estado="sem-sinal" /> <Selo estado="anormal" />
            <Carregando />
            <Erro />
            <Vazio />
        </>
        )} 
       {abaAtual === 'alertas' && <p>Tela Alertas</p>}
      </main>
    </div>
  )
}