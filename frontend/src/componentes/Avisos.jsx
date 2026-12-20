export function Carregando() {
  return <p className="aviso">Carregando…</p>
}

export function Erro({ mensagem = 'Não foi possível carregar os dados.' }) {
  return (
    <p className="aviso aviso-erro" role="alert">
      {mensagem}
    </p>
  )
}

export function Vazio({ mensagem = 'Nada para mostrar.' }) {
  return <p className="aviso">{mensagem}</p>
}