//Essa função chama uma função da api/ e devolve { dados, carregando, erro }.

import { useEffect, useState } from 'react'

export function useCarregar(funcao, intervaloMs) {
  const [dados, setDados] = useState(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState(null)

  useEffect(() => {
    let cancelado = false

    function buscar() {
      funcao()
        .then((resultado) => {
          if (!cancelado) {
            setDados(resultado)
            setErro(null)
          }
        })
        .catch((e) => {
          if (!cancelado) setErro(e)
        })
        .finally(() => {
          if (!cancelado) setCarregando(false)
        })
    }

    buscar()
    const id = intervaloMs ? setInterval(buscar, intervaloMs) : null

    return () => {
      cancelado = true
      if (id) clearInterval(id)
    }
  }, [funcao, intervaloMs])

  return { dados, carregando, erro }
}