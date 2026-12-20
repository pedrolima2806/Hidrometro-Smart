import { ESTADOS } from '../estadoLeitura.js'

export default function Selo({ estado }) {
  const info = ESTADOS[estado] ?? { rotulo: estado, cor: 'var(--sutil)' }

  return (
    <span className="selo" style={{ '--cor-selo': info.cor }}>
      {info.rotulo}
    </span>
  )
}