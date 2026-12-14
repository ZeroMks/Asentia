// Panel de informes bursátiles: posiciones extraídas, cuadres recalculados y alertas de incoherencia
import { useState } from 'react'
import { AlertTriangle, CheckCircle2, Download, Loader2, LineChart, Trash2 } from 'lucide-react'
import { exportPortfolioCsv } from '../services/api'

const eur = (v) =>
  v === null || v === undefined
    ? '—'
    : Number(v).toLocaleString('es-ES', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const pct = (v) =>
  v === null || v === undefined
    ? '—'
    : `${Number(v) > 0 ? '+' : ''}${Number(v).toLocaleString('es-ES', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })} %`
const num = (v) => (v === null || v === undefined ? '—' : Number(v).toLocaleString('es-ES'))

// Celda con el valor declarado y, si no cuadra, el valor correcto recalculado
function CheckedCell({ declared, calculated, format, invalid }) {
  return (
    <div className="text-right">
      <span className={`font-mono ${invalid ? 'font-semibold text-rose-700 line-through' : 'text-slate-700'}`}>
        {format(declared)}
      </span>
      {invalid && (
        <div className="font-mono text-[10px] font-semibold text-emerald-700">→ {format(calculated)}</div>
      )}
    </div>
  )
}

export default function PortfolioTable({ reports, setReports }) {
  const [isExporting, setIsExporting] = useState(false)

  if (!reports || reports.length === 0) return null

  const totalAlertas = reports.reduce((acc, r) => acc + (r.total_alertas || 0), 0)

  const handleExport = async () => {
    if (isExporting) return
    setIsExporting(true)
    try {
      await exportPortfolioCsv(reports)
    } catch (error) {
      alert(`Error al exportar CSV: ${error.message}`)
    } finally {
      setIsExporting(false)
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-600">
            Informes Bursátiles Auditados
          </h2>
          {totalAlertas > 0 ? (
            <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-700">
              <AlertTriangle className="h-3 w-3" />
              {totalAlertas} {totalAlertas === 1 ? 'alerta' : 'alertas'}
            </span>
          ) : (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
              <CheckCircle2 className="h-3 w-3" />
              Todo cuadra
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={handleExport}
          disabled={isExporting}
          className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white shadow-sm transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-400"
        >
          {isExporting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
          Exportar CSV ({reports.length})
        </button>
      </div>

      <div className="space-y-4">
        {reports.map((report) => (
          <div key={report.id} className="rounded-lg border border-slate-200">
            {/* Cabecera del informe */}
            <div className="flex items-start justify-between gap-2 border-b border-slate-200 bg-slate-50 px-3 py-2">
              <div className="flex items-center gap-2">
                <LineChart className="h-4 w-4 text-indigo-500" />
                <div>
                  <p className="text-xs font-semibold text-slate-800">
                    {report.cartera || 'Cartera'}{' '}
                    <span className="font-mono text-[11px] font-normal text-slate-500">{report.referencia}</span>
                  </p>
                  <p className="text-[11px] text-slate-500">
                    {[report.mercado, report.fecha, report.divisa].filter(Boolean).join(' · ')}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setReports((prev) => prev.filter((r) => r.id !== report.id))}
                title="Quitar informe"
                className="rounded p-1 text-slate-400 transition hover:bg-rose-100 hover:text-rose-600"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase text-slate-500">
                    <th className="px-2.5 py-2">Estado</th>
                    <th className="px-2.5 py-2">Valor</th>
                    <th className="px-2.5 py-2 text-right">Títulos</th>
                    <th className="px-2.5 py-2 text-right">Apertura</th>
                    <th className="px-2.5 py-2 text-right">Cierre</th>
                    <th className="px-2.5 py-2 text-right">Var. %</th>
                    <th className="px-2.5 py-2 text-right">Valor total (€)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {report.posiciones.map((pos) => {
                    const badValue =
                      pos.valor_calculado != null &&
                      pos.valor_total != null &&
                      Math.abs(pos.valor_total - pos.valor_calculado) > 0.02
                    const badVar =
                      pos.variacion_calculada != null &&
                      pos.variacion_pct != null &&
                      Math.abs(pos.variacion_pct - pos.variacion_calculada) > 0.05
                    return (
                      <tr key={pos.ticker} className={pos.valida ? 'hover:bg-slate-50/80' : 'bg-rose-50/60'}>
                        <td className="px-2.5 py-2">
                          {pos.valida ? (
                            <span className="inline-flex items-center gap-1 rounded-md bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                              <CheckCircle2 className="h-3 w-3" />
                              OK
                            </span>
                          ) : (
                            <span
                              title={pos.alertas.join(' · ')}
                              className="inline-flex cursor-help items-center gap-1 rounded-md bg-rose-100 px-2 py-0.5 text-[11px] font-medium text-rose-700"
                            >
                              <AlertTriangle className="h-3 w-3" />
                              Revisar
                            </span>
                          )}
                        </td>
                        <td className="px-2.5 py-2">
                          <span className="font-mono text-[11px] font-semibold text-slate-800">{pos.ticker}</span>
                          <div className="text-[10px] text-slate-500">{pos.nombre}</div>
                        </td>
                        <td className="px-2.5 py-2 text-right font-mono text-slate-700">{num(pos.titulos)}</td>
                        <td className="px-2.5 py-2 text-right font-mono text-slate-700">{eur(pos.apertura)}</td>
                        <td className="px-2.5 py-2 text-right font-mono text-slate-700">{eur(pos.cierre)}</td>
                        <td className="px-2.5 py-2">
                          <CheckedCell
                            declared={pos.variacion_pct}
                            calculated={pos.variacion_calculada}
                            format={pct}
                            invalid={badVar}
                          />
                        </td>
                        <td className="px-2.5 py-2">
                          <CheckedCell
                            declared={pos.valor_total}
                            calculated={pos.valor_calculado}
                            format={eur}
                            invalid={badValue}
                          />
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>

            {/* Totales declarados vs recalculados */}
            <div className="grid grid-cols-3 gap-2 border-t border-slate-200 bg-slate-50 px-3 py-2 text-[11px]">
              <div>
                <p className="text-slate-500">Títulos</p>
                <p className="font-mono font-semibold text-slate-800">
                  {num(report.total_titulos)}
                  {report.total_titulos != null &&
                    Math.abs(report.total_titulos - report.total_titulos_calculado) > 0.0001 && (
                      <span className="text-emerald-700"> → {num(report.total_titulos_calculado)}</span>
                    )}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Emisores</p>
                <p className="font-mono font-semibold text-slate-800">
                  {num(report.num_emisores)}
                  {report.num_emisores != null && report.num_emisores !== report.num_emisores_calculado && (
                    <span className="text-emerald-700"> → {num(report.num_emisores_calculado)}</span>
                  )}
                </p>
              </div>
              <div>
                <p className="text-slate-500">Valoración total</p>
                <p className="font-mono font-semibold text-slate-800">
                  {eur(report.valoracion_total)} €
                  {report.valoracion_total != null &&
                    Math.abs(report.valoracion_total - report.valoracion_calculada) > 0.02 && (
                      <span className="text-emerald-700"> → {eur(report.valoracion_calculada)} €</span>
                    )}
                </p>
              </div>
            </div>

            {/* Alertas detalladas */}
            {report.total_alertas > 0 && (
              <div className="space-y-1 border-t border-rose-200 bg-rose-50 p-2.5 text-[11px] text-rose-800">
                <p className="font-semibold">Alertas de auditoría detectadas:</p>
                {report.posiciones.flatMap((pos) => pos.alertas).map((a, i) => (
                  <p key={`p-${i}`}>• {a}</p>
                ))}
                {report.alertas.map((a, i) => (
                  <p key={`g-${i}`}>• {a}</p>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
