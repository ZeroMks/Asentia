// Panel de datos extraídos, alertas de incoherencia y botón CSV
import { useState } from 'react'
import {
  Download,
  CheckCircle2,
  AlertTriangle,
  Trash2,
  Receipt,
  Loader2,
} from 'lucide-react'
import { exportInvoicesCsv } from '../services/api'

export default function InvoiceTable({ invoices, setInvoices }) {
  const [isExporting, setIsExporting] = useState(false)

  // Permite editar campos y revalida matemáticamente Base + IVA = Total
  const handleFieldChange = (id, field, rawValue) => {
    setInvoices((prev) =>
      prev.map((inv) => {
        if (inv.id !== id) return inv

        const isNumeric = ['base_imponible', 'tipo_iva', 'iva', 'total'].includes(field)
        const value = isNumeric ? parseFloat(rawValue) || 0 : rawValue
        const updated = { ...inv, [field]: value }

        const expectedTotal = Number((updated.base_imponible + updated.iva).toFixed(2))
        const actualTotal = Number(updated.total.toFixed(2))
        const isMathValid = Math.abs(expectedTotal - actualTotal) <= 0.02

        updated.valida = isMathValid
        updated.alertas = isMathValid
          ? []
          : [
              `Base + IVA (${expectedTotal.toFixed(2)} €) no coincide con el Total (${actualTotal.toFixed(2)} €)`,
            ]

        return updated
      })
    )
  }

  const handleDelete = (id) => {
    setInvoices((prev) => prev.filter((inv) => inv.id !== id))
  }

  const handleExport = async () => {
    if (invoices.length === 0 || isExporting) return
    setIsExporting(true)
    try {
      await exportInvoicesCsv(invoices)
    } catch (error) {
      alert(`Error al exportar CSV: ${error.message}`)
    } finally {
      setIsExporting(false)
    }
  }

  const totalAcumulado = invoices.reduce((acc, inv) => acc + (Number(inv.total) || 0), 0)
  const totalAlertas = invoices.filter((inv) => !inv.valida).length

  return (
    <div className="flex flex-1 flex-col rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      {/* Cabecera de la tabla */}
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-600">
              Facturas Extraídas y Auditadas
            </h2>
            {totalAlertas > 0 && (
              <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-700">
                <AlertTriangle className="h-3 w-3" />
                {totalAlertas} {totalAlertas === 1 ? 'alerta' : 'alertas'}
              </span>
            )}
          </div>
          <p className="text-[11px] text-slate-400">
            Haz clic en cualquier celda para corregir datos antes de exportar
          </p>
        </div>

        <button
          type="button"
          onClick={handleExport}
          disabled={invoices.length === 0 || isExporting}
          className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white shadow-sm transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-400"
        >
          {isExporting ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
          ) : (
            <Download className="h-3.5 w-3.5" />
          )}
          Exportar CSV ({invoices.length})
        </button>
      </div>

      {/* Contenido vacío o tabla */}
      {invoices.length === 0 ? (
        <div className="flex flex-1 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/50 p-8 text-center">
          <Receipt className="mb-2 h-8 w-8 text-slate-300" />
          <p className="text-xs font-medium text-slate-500">Aún no hay facturas auditadas</p>
          <p className="mt-1 max-w-xs text-[11px] text-slate-400">
            Sube una factura en PDF en el panel superior para extraer emisor, NIF, base, IVA y comprobar cuadres.
          </p>
        </div>
      ) : (
        <div className="flex-1 overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase text-slate-500">
                <th className="px-2.5 py-2">Estado</th>
                <th className="px-2.5 py-2">Emisor / NIF</th>
                <th className="px-2.5 py-2">Nº Factura</th>
                <th className="px-2.5 py-2 text-right">Base (€)</th>
                <th className="px-2.5 py-2 text-right">IVA (€)</th>
                <th className="px-2.5 py-2 text-right">Total (€)</th>
                <th className="px-2.5 py-2 text-center">Acción</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {invoices.map((inv) => (
                <tr
                  key={inv.id}
                  className={inv.valida ? 'hover:bg-slate-50/80' : 'bg-rose-50/60 hover:bg-rose-50'}
                >
                  {/* Estado de validación */}
                  <td className="px-2.5 py-2">
                    {inv.valida ? (
                      <span
                        title="Factura cuadrada correctamente"
                        className="inline-flex items-center gap-1 rounded-md bg-emerald-100 px-2 py-0.5 text-[11px] font-medium text-emerald-700"
                      >
                        <CheckCircle2 className="h-3 w-3" />
                        OK
                      </span>
                    ) : (
                      <span
                        title={inv.alertas?.join(' · ') || 'Descuadre detectado'}
                        className="inline-flex cursor-help items-center gap-1 rounded-md bg-rose-100 px-2 py-0.5 text-[11px] font-medium text-rose-700"
                      >
                        <AlertTriangle className="h-3 w-3" />
                        Revisar
                      </span>
                    )}
                  </td>

                  {/* Emisor y NIF */}
                  <td className="px-2.5 py-2">
                    <input
                      type="text"
                      value={inv.emisor}
                      onChange={(e) => handleFieldChange(inv.id, 'emisor', e.target.value)}
                      className="w-full rounded border border-transparent bg-transparent px-1 py-0.5 font-medium text-slate-800 focus:border-indigo-400 focus:bg-white focus:outline-none"
                    />
                    <input
                      type="text"
                      value={inv.nif}
                      onChange={(e) => handleFieldChange(inv.id, 'nif', e.target.value)}
                      className="w-full rounded border border-transparent bg-transparent px-1 font-mono text-[10px] text-slate-500 focus:border-indigo-400 focus:bg-white focus:outline-none"
                    />
                  </td>

                  {/* Número de factura */}
                  <td className="px-2.5 py-2 font-mono text-[11px] text-slate-600">
                    {inv.numero_factura}
                  </td>

                  {/* Base Imponible */}
                  <td className="px-2.5 py-2 text-right">
                    <input
                      type="number"
                      step="0.01"
                      value={inv.base_imponible}
                      onChange={(e) => handleFieldChange(inv.id, 'base_imponible', e.target.value)}
                      className="w-20 rounded border border-transparent bg-transparent px-1 py-0.5 text-right font-mono text-slate-700 focus:border-indigo-400 focus:bg-white focus:outline-none"
                    />
                  </td>

                  {/* IVA */}
                  <td className="px-2.5 py-2 text-right">
                    <input
                      type="number"
                      step="0.01"
                      value={inv.iva}
                      onChange={(e) => handleFieldChange(inv.id, 'iva', e.target.value)}
                      className="w-16 rounded border border-transparent bg-transparent px-1 py-0.5 text-right font-mono text-slate-700 focus:border-indigo-400 focus:bg-white focus:outline-none"
                    />
                  </td>

                  {/* Total */}
                  <td className="px-2.5 py-2 text-right">
                    <input
                      type="number"
                      step="0.01"
                      value={inv.total}
                      onChange={(e) => handleFieldChange(inv.id, 'total', e.target.value)}
                      className={`w-20 rounded border border-transparent bg-transparent px-1 py-0.5 text-right font-mono font-semibold focus:border-indigo-400 focus:bg-white focus:outline-none ${
                        inv.valida ? 'text-slate-900' : 'text-rose-700'
                      }`}
                    />
                  </td>

                  {/* Eliminar fila */}
                  <td className="px-2.5 py-2 text-center">
                    <button
                      type="button"
                      onClick={() => handleDelete(inv.id)}
                      title="Eliminar factura"
                      className="rounded p-1 text-slate-400 transition hover:bg-rose-100 hover:text-rose-600"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {/* Listado de alertas detalladas debajo si hay descuadres */}
          {totalAlertas > 0 && (
            <div className="mt-3 space-y-1 rounded-lg border border-rose-200 bg-rose-50 p-2.5 text-[11px] text-rose-800">
              <p className="font-semibold">Alertas de auditoría detectadas:</p>
              {invoices
                .filter((inv) => !inv.valida)
                .map((inv) => (
                  <p key={`alert-${inv.id}`}>
                    • <span className="font-mono font-medium">{inv.numero_factura}</span>:{' '}
                    {inv.alertas.join(' · ')}
                  </p>
                ))}
            </div>
          )}
        </div>
      )}

      {/* Pie con resumen total */}
      {invoices.length > 0 && (
        <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5 text-xs">
          <span className="text-slate-500">Total acumulado en sesión:</span>
          <span className="font-mono text-sm font-bold text-slate-900">
            {totalAcumulado.toFixed(2)} €
          </span>
        </div>
      )}
    </div>
  )
}