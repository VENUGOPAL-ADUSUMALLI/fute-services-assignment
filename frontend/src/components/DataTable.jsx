import EmptyState from "./EmptyState.jsx";

/** columns: [{ key, header, render?(row), className? }] */
export default function DataTable({ columns, rows, rowKey = "id", onRowClick, emptyTitle = "Nothing here yet", emptyDescription }) {
  if (!rows?.length) return <EmptyState title={emptyTitle} description={emptyDescription} />;
  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead className="border-b border-slate-200 bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
          <tr>{columns.map((c) => <th key={c.key} className={`px-4 py-2 font-medium ${c.className || ""}`}>{c.header}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((row) => (
            <tr key={row[rowKey]} onClick={onRowClick ? () => onRowClick(row) : undefined}
                className={onRowClick ? "cursor-pointer hover:bg-slate-50" : ""}>
              {columns.map((c) => (
                <td key={c.key} className={`px-4 py-2.5 align-top ${c.className || ""}`}>{c.render ? c.render(row) : row[c.key]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
