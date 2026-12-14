// Layout principal (Sidebar + Chat + Panel de facturas)
import { useState } from 'react'
import Sidebar from './components/Sidebar'
import ChatWindow from './components/ChatWindow'
import PdfUploader from './components/PdfUploader'
import InvoiceTable from './components/InvoiceTable'
import PortfolioTable from './components/PortfolioTable'

export default function App() {
  // Identificador único de sesión para la memoria conversacional
  const [sessionId] = useState(() => `sesion-${crypto.randomUUID().slice(0, 8)}`)

  // Configuración del proveedor LLM y modelo activo
  const [provider, setProvider] = useState('ollama')
  const [model, setModel] = useState('llama3.2')

  // Documentos subidos al RAG y facturas estructuradas extraídas
  const [documents, setDocuments] = useState([])
  const [invoices, setInvoices] = useState([])
  const [portfolios, setPortfolios] = useState([])

  // Pestaña activa en el panel derecho (vista móvil/compacta o modo enfoque)
  const [activeTab, setActiveTab] = useState('split') // 'split' | 'chat' | 'invoices'

  const handleDocumentUploaded = (uploadResponse) => {
    setDocuments((prev) => [
      ...prev,
      {
        filename: uploadResponse.filename,
        chunks: uploadResponse.chunks_indexed,
        uploadedAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ])

    if (uploadResponse.invoice) {
      setInvoices((prev) => [...prev, uploadResponse.invoice])
    }
    if (uploadResponse.portfolio) {
      setPortfolios((prev) => [...prev, uploadResponse.portfolio])
    }
  }

  return (
    <div className="flex h-screen overflow-hidden bg-slate-100">
      {/* Barra lateral: Selector Ollama/API, modelos y PDFs indexados */}
      <Sidebar
        provider={provider}
        setProvider={setProvider}
        model={model}
        setModel={setModel}
        documents={documents}
        sessionId={sessionId}
      />

      {/* Área principal de trabajo */}
      <div className="flex flex-1 flex-col overflow-hidden">
        {/* Cabecera superior */}
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-3 shadow-sm">
          <div>
            <h1 className="text-lg font-semibold text-slate-800">Asentia Copilot</h1>
            <p className="text-xs text-slate-500">
              Auditoría de facturas, extracción fiscal y consultas sobre normativa
            </p>
          </div>

          {/* Selector de vista rápido */}
          <div className="flex items-center gap-1 rounded-lg bg-slate-100 p-1 text-xs font-medium">
            <button
              onClick={() => setActiveTab('split')}
              className={`rounded-md px-3 py-1.5 transition ${
                activeTab === 'split'
                  ? 'bg-white text-indigo-600 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Vista Dividida
            </button>
            <button
              onClick={() => setActiveTab('chat')}
              className={`rounded-md px-3 py-1.5 transition ${
                activeTab === 'chat'
                  ? 'bg-white text-indigo-600 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Solo Chat
            </button>
            <button
              onClick={() => setActiveTab('invoices')}
              className={`rounded-md px-3 py-1.5 transition ${
                activeTab === 'invoices'
                  ? 'bg-white text-indigo-600 shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Facturas ({invoices.length + portfolios.length})
            </button>
          </div>
        </header>

        {/* Contenido dinámico: Chat + Subida/Tabla de Facturas */}
        <main className="flex flex-1 gap-4 overflow-hidden p-4">
          {(activeTab === 'split' || activeTab === 'chat') && (
            <section className="flex flex-1 flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
              <ChatWindow
                sessionId={sessionId}
                provider={provider}
                model={model}
              />
            </section>
          )}

          {(activeTab === 'split' || activeTab === 'invoices') && (
            <section className="flex flex-1 flex-col gap-4 overflow-y-auto">
              <PdfUploader
                sessionId={sessionId}
                provider={provider}
                model={model}
                onUploadSuccess={handleDocumentUploaded}
              />
              <InvoiceTable
                invoices={invoices}
                setInvoices={setInvoices}
              />
              <PortfolioTable reports={portfolios} setReports={setPortfolios} />
            </section>
          )}
        </main>
      </div>
    </div>
  )
}