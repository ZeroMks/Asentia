// Cliente HTTP (fetch/axios) centralizado hacia FastAPI
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'

export const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true'

// Simulación de latencia de red para probar estados de carga
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

/**
 * 1. GET /api/models
 * Obtiene los modelos disponibles en Ollama (local) y en la API externa.
 */
export async function fetchModels() {
  if (USE_MOCK) {
    await delay(300)
    return {
      ollama: ['llama3.2', 'mistral', 'qwen2.5'],
      api: ['openai/gpt-oss-20b'],
    }
  }

  const response = await fetch(`${API_BASE_URL}/models`)
  if (!response.ok) throw new Error('Error al obtener los modelos disponibles')
  return response.json()
}

/**
 * 2. POST /api/chat
 * Envía un mensaje al copiloto con el proveedor, modelo y session_id activos.
 */
export async function sendChatMessage({ session_id, message, provider, model }) {
  if (USE_MOCK) {
    await delay(900)
    return {
      reply: `[Modo Demo · ${provider.toUpperCase()} / ${model}] He analizado tu consulta: "${message}". Según los documentos cargados en la sesión, todas las bases imponibles y cuotas de IVA están cuadradas salvo las alertas marcadas en rojo en la tabla.`,
      sources: ['factura_suministros_marzo.pdf'],
    }
  }

  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id, message, provider, model }),
  })

  if (!response.ok) throw new Error('Error al comunicarse con el copiloto')
  return response.json()
}

/**
 * 3. POST /api/documents/upload
 * Sube un PDF al RAG y devuelve los datos estructurados si es una factura.
 */
export async function uploadDocument(file, sessionId, provider, model) {
  if (USE_MOCK) {
    await delay(1200)
    const isEven = Math.random() > 0.35
    const base = 1000.0
    const iva = 210.0
    const total = isEven ? 1210.0 : 1250.0 // Simula un descuadre matemático ocasional

    return {
      filename: file.name,
      chunks_indexed: 4,
      invoice: {
        id: crypto.randomUUID(),
        emisor: 'Suministros Norte S.L.',
        nif: 'B12345678',
        numero_factura: `FAC-2026-${Math.floor(100 + Math.random() * 900)}`,
        fecha: new Date().toISOString().slice(0, 10),
        base_imponible: base,
        tipo_iva: 21,
        iva: iva,
        total: total,
        categoria: 'Suministros',
        valida: isEven,
        alertas: isEven ? [] : ['Base + IVA (1210.00 €) no coincide con el Total (1250.00 €)'],
      },
    }
  }

  const formData = new FormData()
  formData.append('file', file)
  formData.append('session_id', sessionId)
  formData.append('provider', provider)
  formData.append('model', model)

  let response
  try {
    response = await fetch(`${API_BASE_URL}/documents/upload`, {
      method: 'POST',
      body: formData,
    })
  } catch {
    throw new Error('No se pudo conectar con el backend (http://localhost:8000). ¿Está arrancado uvicorn?')
  }

  if (!response.ok) {
    // FastAPI devuelve el motivo del error en el campo "detail"
    let detail = ''
    try {
      const body = await response.json()
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? '')
    } catch {
      /* respuesta sin JSON */
    }
    throw new Error(`Error ${response.status} al procesar el PDF${detail ? `: ${detail}` : ''}`)
  }
  return response.json()
}

/**
 * 4. POST /api/export/csv
 * Genera y descarga el CSV con las facturas validadas.
 */
export async function exportInvoicesCsv(invoices) {
  if (USE_MOCK) {
    await delay(400)
    const headers = ['Emisor', 'NIF', 'Numero Factura', 'Fecha', 'Base Imponible', 'Tipo IVA %', 'IVA', 'Total', 'Categoria', 'Valida']
    const rows = invoices.map((inv) => [
      `"${inv.emisor}"`,
      inv.nif,
      inv.numero_factura,
      inv.fecha,
      inv.base_imponible,
      inv.tipo_iva,
      inv.iva,
      inv.total,
      `"${inv.categoria}"`,
      inv.valida ? 'SI' : 'NO',
    ])

    const csvContent = [headers.join(';'), ...rows.map((r) => r.join(';'))].join('\n')
    const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' })
    triggerDownload(blob, 'asentia_facturas_demo.csv')
    return
  }

  const response = await fetch(`${API_BASE_URL}/export/csv`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ invoices }),
  })

  if (!response.ok) throw new Error('Error al exportar el archivo CSV')
  const blob = await response.blob()
  triggerDownload(blob, 'asentia_facturas.csv')
}

/**
 * 5. POST /api/export/portfolio-csv
 * Descarga el CSV con las posiciones y alertas de los informes bursátiles.
 */
export async function exportPortfolioCsv(reports) {
  const response = await fetch(`${API_BASE_URL}/export/portfolio-csv`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reports }),
  })

  if (!response.ok) throw new Error('Error al exportar el archivo CSV')
  const blob = await response.blob()
  triggerDownload(blob, 'asentia_cartera.csv')
}

function triggerDownload(blob, filename) {
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
}