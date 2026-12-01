// Historial de mensajes y caja de texto del copiloto
import { useState, useRef, useEffect } from 'react'
import { Send, Bot, User, FileText, Loader2, Sparkles, Trash2 } from 'lucide-react'
import { sendChatMessage } from '../services/api'

const INITIAL_MESSAGE = {
  id: 'welcome',
  role: 'assistant',
  content:
    'Hola, soy tu copiloto contable y fiscal de Asentia. Sube facturas o normativa en PDF a la derecha y pregúntame sobre bases imponibles, cuotas de IVA, posibles descuadres o deducciones aplicables.',
  sources: [],
  timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
}

const QUICK_PROMPTS = [
  '¿Hay alguna factura con descuadre de IVA?',
  'Resume los importes totales por proveedor',
  '¿Qué gastos de las facturas subidas son deducibles?',
]

export default function ChatWindow({ sessionId, provider, model }) {
  const [messages, setMessages] = useState([INITIAL_MESSAGE])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isLoading])

  const handleSend = async (textToSend = input) => {
    const trimmed = textToSend.trim()
    if (!trimmed || isLoading) return

    const userMsg = {
      id: crypto.randomUUID(),
      role: 'user',
      content: trimmed,
      sources: [],
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    }

    setMessages((prev) => [...prev, userMsg])
    setInput('')
    setIsLoading(true)

    try {
      const response = await sendChatMessage({
        session_id: sessionId,
        message: trimmed,
        provider,
        model,
      })

      const assistantMsg = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: response.reply,
        sources: response.sources || [],
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      }

      setMessages((prev) => [...prev, assistantMsg])
    } catch (error) {
      const errorMsg = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: `No se pudo obtener respuesta del servidor (${error.message}). Comprueba que el backend esté activo o revisa la configuración.`,
        sources: [],
        isError: true,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      }
      setMessages((prev) => [...prev, errorMsg])
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleClearChat = () => {
    setMessages([
      {
        ...INITIAL_MESSAGE,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ])
  }

  return (
    <div className="flex h-full flex-col bg-white">
      {/* Cabecera interna del chat */}
      <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />
          <span className="text-xs font-semibold text-slate-700">
            Consulta Fiscal &amp; Auditoría
          </span>
          <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-500">
            {provider} · {model}
          </span>
        </div>

        <button
          type="button"
          onClick={handleClearChat}
          title="Limpiar conversación"
          className="flex items-center gap-1 rounded-md px-2 py-1 text-xs text-slate-400 transition hover:bg-slate-100 hover:text-slate-600"
        >
          <Trash2 className="h-3.5 w-3.5" />
          Limpiar
        </button>
      </div>

      {/* Área de mensajes */}
      <div className="flex-1 space-y-4 overflow-y-auto p-5">
        {messages.map((msg) => {
          const isUser = msg.role === 'user'

          return (
            <div
              key={msg.id}
              className={`flex items-start gap-3 ${isUser ? 'flex-row-reverse' : ''}`}
            >
              {/* Avatar */}
              <div
                className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
                  isUser
                    ? 'bg-slate-800 text-white'
                    : msg.isError
                      ? 'bg-rose-100 text-rose-600'
                      : 'bg-indigo-600 text-white'
                }`}
              >
                {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
              </div>

              {/* Burbuja de texto */}
              <div
                className={`max-w-[80%] space-y-2 rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  isUser
                    ? 'bg-slate-800 text-white'
                    : msg.isError
                      ? 'border border-rose-200 bg-rose-50 text-rose-800'
                      : 'border border-slate-200 bg-slate-50 text-slate-800'
                }`}
              >
                <p className="whitespace-pre-wrap">{msg.content}</p>

                {/* Fuentes PDF citadas por el RAG */}
                {msg.sources && msg.sources.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5 border-t border-slate-200/80 pt-2">
                    <span className="text-[11px] font-medium text-slate-400">Fuentes:</span>
                    {msg.sources.map((src, index) => (
                      <span
                        key={`${src}-${index}`}
                        className="inline-flex items-center gap-1 rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700"
                      >
                        <FileText className="h-3 w-3" />
                        {src}
                      </span>
                    ))}
                  </div>
                )}

                <span
                  className={`block text-[10px] ${
                    isUser ? 'text-right text-slate-400' : 'text-slate-400'
                  }`}
                >
                  {msg.timestamp}
                </span>
              </div>
            </div>
          )
        })}

        {/* Indicador de escribiendo */}
        {isLoading && (
          <div className="flex items-start gap-3">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-600 text-white">
              <Bot className="h-4 w-4" />
            </div>
            <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-500">
              <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
              Analizando documentos y redactando respuesta...
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Sugerencias rápidas (solo visibles al inicio) */}
      {messages.length === 1 && !isLoading && (
        <div className="flex flex-wrap gap-1.5 border-t border-slate-100 bg-slate-50/60 px-5 py-2.5">
          <span className="flex items-center gap-1 text-[11px] font-medium text-slate-400">
            <Sparkles className="h-3 w-3 text-indigo-500" />
            Sugerencias:
          </span>
          {QUICK_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => handleSend(prompt)}
              className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs text-slate-600 transition hover:border-indigo-300 hover:text-indigo-600"
            >
              {prompt}
            </button>
          ))}
        </div>
      )}

      {/* Caja de entrada */}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          handleSend()
        }}
        className="border-t border-slate-200 bg-white p-4"
      >
        <div className="flex items-end gap-2">
          <textarea
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Escribe tu consulta sobre las facturas o normativa fiscal... (Enter para enviar)"
            className="max-h-32 flex-1 resize-none rounded-xl border border-slate-300 bg-slate-50 px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none"
          />
          <button
            type="submit"
            disabled={!input.trim() || isLoading}
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </form>
    </div>
  )
}