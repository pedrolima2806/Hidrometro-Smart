//Essa função chama uma função da api/ e devolve { dados, carregando, erro }.

import { useEffect, useState } from 'react'

export function useCarregar(funcao) {
  const [dados, setDados] = useState(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState(null)

  useEffect(() => {
    let cancelado = false

    funcao()
      .then((resultado) => {
        if (!cancelado) setDados(resultado)
      })
      .catch((e) => {
        if (!cancelado) setErro(e)
      })
      .finally(() => {
        if (!cancelado) setCarregando(false)
      })

    return () => {
      cancelado = true
    }
  }, [funcao])

  return { dados, carregando, erro }
}