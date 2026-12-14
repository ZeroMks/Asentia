// Zona drag & drop para subir facturas o normativa en PDF
import { useState, useRef } from 'react'
import { UploadCloud, Loader2, CheckCircle2, AlertCircle } from 'lucide-react'
import { uploadDocument } from '../services/api'

export default function PdfUploader({ sessionId, provider, model, onUploadSuccess }) {
  const [isDragging, setIsDragging] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [feedback, setFeedback] = useState(null) // { type: 'success' | 'error', text: string }
  const fileInputRef = useRef(null)

  const processFile = async (file) => {
    if (!file) return

    if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
      setFeedback({ type: 'error', text: 'Solo se admiten archivos en formato PDF.' })
      return
    }

    setIsUploading(true)
    setFeedback(null)

    try {
      const response = await uploadDocument(file, sessionId, provider, model)
      onUploadSuccess(response)

      const extraMsg = response.portfolio
        ? `Informe bursátil analizado (${response.portfolio.posiciones.length} posiciones, ${response.portfolio.total_alertas} ${response.portfolio.total_alertas === 1 ? 'alerta' : 'alertas'}).`
        : response.invoice
          ? `Factura extraída (${response.invoice.emisor}).`
          : 'Documento indexado en la base de conocimiento.'

      setFeedback({
        type: 'success',
        text: `"${response.filename}" procesado (${response.chunks_indexed} fragmentos). ${extraMsg}`,
      })
    } catch (error) {
      setFeedback({
        type: 'error',
        text: error.message || 'Error al procesar el documento PDF.',
      })
    } finally {
      setIsUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files?.[0]
    processFile(file)
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-600">
          Carga de Facturas y Normativa (PDF)
        </h2>
        <span className="text-[11px] text-slate-400">Extracción JSON + Indexación RAG</span>
      </div>

      {/* Zona Drag & Drop */}
      <div
        onDragOver={(e) => {
          e.preventDefault()
          setIsDragging(true)
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleDrop}
        onClick={() => !isUploading && fileInputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-6 text-center transition ${
          isDragging
            ? 'border-indigo-500 bg-indigo-50/60'
            : 'border-slate-300 bg-slate-50/70 hover:border-indigo-400 hover:bg-slate-50'
        } ${isUploading ? 'pointer-events-none opacity-70' : ''}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          onChange={(e) => processFile(e.target.files?.[0])}
          className="hidden"
        />

        {isUploading ? (
          <>
            <Loader2 className="mb-2 h-7 w-7 animate-spin text-indigo-600" />
            <p className="text-xs font-medium text-slate-700">
              Extrayendo datos contables e indexando fragmentos...
            </p>
          </>
        ) : (
          <>
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-full bg-indigo-100 text-indigo-600">
              <UploadCloud className="h-5 w-5" />
            </div>
            <p className="text-xs font-medium text-slate-700">
              Arrastra un PDF aquí o <span className="text-indigo-600 underline">examina tu equipo</span>
            </p>
            <p className="mt-1 text-[11px] text-slate-400">
              Soporta facturas de proveedores o manuales fiscales en PDF
            </p>
          </>
        )}
      </div>

      {/* Mensaje de estado tras subir */}
      {feedback && (
        <div
          className={`mt-3 flex items-start gap-2 rounded-lg px-3 py-2 text-xs ${
            feedback.type === 'success'
              ? 'border border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border border-rose-200 bg-rose-50 text-rose-800'
          }`}
        >
          {feedback.type === 'success' ? (
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
          ) : (
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          )}
          <span>{feedback.text}</span>
        </div>
      )}
    </div>
  )
}