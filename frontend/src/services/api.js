const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  'http://127.0.0.1:5000/api'


/**
 * Realiza solicitudes HTTP al backend Flask.
 *
 * Centraliza:
 * - La configuración de fetch.
 * - La lectura de respuestas JSON.
 * - El manejo de errores HTTP.
 */
async function request(path, options = {}) {
  let response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,

      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      }
    })

  } catch (error) {
    throw new Error(
      'No se pudo establecer conexión con el backend Flask.'
    )
  }

  const contentType =
    response.headers.get('content-type') || ''

  let payload = null

  if (contentType.includes('application/json')) {
    try {
      payload = await response.json()
    } catch {
      throw new Error(
        'El backend devolvió una respuesta JSON inválida.'
      )
    }
  }

  if (!response.ok) {
    throw new Error(
      payload?.error ||
      payload?.message ||
      `Error del servidor (${response.status}).`
    )
  }

  if (payload === null) {
    throw new Error(
      'El backend no devolvió una respuesta JSON válida.'
    )
  }

  return payload
}


/**
 * Servicios disponibles para comunicarse con Flask.
 */
export const api = {

  health() {
    return request('/health')
  },

  getEstablishments() {
    return request('/establishments')
  },

  computeRoute(data) {
    return request('/routes/compute', {
      method: 'POST',
      body: JSON.stringify(data)
    })
  },

  compareRoutes(data) {
    return request('/routes/compare', {
      method: 'POST',
      body: JSON.stringify(data)
    })
  }

}