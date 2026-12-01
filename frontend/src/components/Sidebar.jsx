// Selector Ollama vs API, elección de modelo y documentos activos
import { useEffect, useState } from 'react'
import { Cpu, Cloud, FileText, Sparkles, Hash } from 'lucide-react'
import { fetchModels, USE_MOCK } from '../services/api'

export default function Sidebar({
  provider,
  setProvider,
  model,
  setModel,
  documents,
  sessionId,
}) {
  const [availableModels, setAvailableModels] = useState({
    ollama: ['llama3.2'],
    api: ['gemini-2.5-flash'],
  })
  const [loadingModels, setLoadingModels] = useState(true)

  useEffect(() => {
    let isMounted = true
    fetchModels()
      .then((data) => {
        if (!isMounted) return
        setAvailableModels(data)
        if (data[provider]?.length > 0 && !data[provider].includes(model)) {
          setModel(data[provider][0])
        }
      })
      .catch((err) => console.error('Error cargando modelos:', err))
      .finally(() => {
        if (isMounted) setLoadingModels(false)
      })

    return () => {
      isMounted = false
    }
  }, [])

  const handleProviderChange = (newProvider) => {
    setProvider(newProvider)
    const modelsForProvider = availableModels[newProvider] || []
    if (modelsForProvider.length > 0) {
      setModel(modelsForProvider[0])
    }
  }

  const currentModels = availableModels[provider] || []

  return (
    <aside className="flex w-72 flex-col justify-between border-r border-slate-200 bg-slate-900 text-slate-100">
      <div className="space-y-6 p-5">
        {/* Logo y marca */}
        <div className="flex items-center gap-2.5 border-b border-slate-800 pb-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white shadow-md">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <span className="text-base font-bold tracking-tight text-white">ASENTIA</span>
            <span className="block text-[11px] font-medium text-indigo-400">
              AI Tax &amp; Accounting
            </span>
          </div>
        </div>

        {/* Selector de Proveedor (Local vs API) */}
        <div className="space-y-2">
          <label className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Motor de Inferencia
          </label>
          <div className="grid grid-cols-2 gap-2 rounded-lg bg-slate-800 p-1">
            <button
              type="button"
              onClick={() => handleProviderChange('ollama')}
              className={`flex items-center justify-center gap-1.5 rounded-md py-2 text-xs font-medium transition ${
                provider === 'ollama'
                  ? 'bg-indigo-600 text-white shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Cpu className="h-3.5 w-3.5" />
              Ollama Local
            </button>
            <button
              type="button"
              onClick={() => handleProviderChange('api')}
              className={`flex items-center justify-center gap-1.5 rounded-md py-2 text-xs font-medium transition ${
                provider === 'api'
                  ? 'bg-indigo-600 text-white shadow'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <Cloud className="h-3.5 w-3.5" />
              API Externa
            </button>
          </div>
        </div>

        {/* Selector de Modelo */}
        <div className="space-y-2">
          <label
            htmlFor="model-select"
            className="text-xs font-semibold uppercase tracking-wider text-slate-400"
          >
            Modelo Activo
          </label>
          <select
            id="model-select"
            value={model}
            disabled={loadingModels}
            onChange={(e) => setModel(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
          >
            {currentModels.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
          <p className="text-[11px] text-slate-400">
            {provider === 'ollama'
              ? 'Ejecución privada en local sin salida de datos.'
              : 'Inferencia en la nube de alta capacidad.'}
          </p>
        </div>

        {/* Documentos activos en el RAG */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Base Documental (RAG)
            </span>
            <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[11px] text-slate-300">
              {documents.length}
            </span>
          </div>

          {documents.length === 0 ? (
            <div className="rounded-lg border border-dashed border-slate-700 p-3 text-center text-xs text-slate-500">
              Sube facturas o normativa PDF para indexarlas en esta sesión.
            </div>
          ) : (
            <ul className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
              {documents.map((doc, idx) => (
                <li
                  key={`${doc.filename}-${idx}`}
                  className="flex items-start gap-2 rounded-lg bg-slate-800/70 p-2 text-xs"
                >
                  <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-400" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium text-slate-200" title={doc.filename}>
                      {doc.filename}
                    </p>
                    <p className="text-[10px] text-slate-400">
                      {doc.chunks} fragmentos · {doc.uploadedAt}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Pie del Sidebar: ID de sesión y badge de modo */}
      <div className="border-t border-slate-800 p-4 text-xs text-slate-400">
        <div className="flex items-center justify-between">
          <span className="flex items-center gap-1 font-mono text-[11px]">
            <Hash className="h-3 w-3 text-slate-500" />
            {sessionId}
          </span>
          <span
            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
              USE_MOCK
                ? 'bg-amber-500/20 text-amber-300'
                : 'bg-emerald-500/20 text-emerald-300'
            }`}
          >
            {USE_MOCK ? 'MOCK' : 'API LIVE'}
          </span>
        </div>
      </div>
    </aside>
  )
}