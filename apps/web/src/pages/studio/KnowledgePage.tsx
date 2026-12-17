import { Search } from "lucide-react";
import { useState } from "react";
import { Badge } from "../../components/ui/badge";
import { Card, CardHeader } from "../../components/ui/card";
import { knowledgeTypeLabel } from "../../lib/library";
import { useKnowledgeSearch, useStudioKnowledge } from "../../lib/studio";
import { LibraryPanel } from "./LibraryPanel";
import { Notice } from "./shared";

export function KnowledgePage() {
  const sources = useStudioKnowledge();
  const [query, setQuery] = useState("");
  const results = useKnowledgeSearch(query.trim());
  return (
    <div className="space-y-4">
      <Card>
        <CardHeader title="Fuentes asignables" subtitle="El REBT y los documentos procesados de tu organización" />
        <ul className="space-y-2 p-5">
          {(sources.data ?? []).map((item) => (
            <li key={item.id} className="rounded-lg border border-edge bg-deep p-3">
              <p className="flex flex-wrap items-center gap-2 text-sm font-medium text-white">
                {item.name}
                <Badge tone={item.available ? "green" : "amber"}>{item.available ? "Consultable" : "Aún no"}</Badge>
                <Badge tone="blue">{knowledgeTypeLabel(item.knowledge_type)}</Badge>
              </p>
              <p className="mt-1 text-xs text-mist">
                {item.chunks} fragmentos · {item.detail}
              </p>
            </li>
          ))}
        </ul>
      </Card>
      <LibraryPanel />
      <Card>
        <CardHeader
          title="Probar la búsqueda"
          subtitle="REBT y biblioteca juntos. Cada resultado trae la cita; si no hay fuente, no se inventa."
        />
        <div className="space-y-3 p-5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mist" />
            <input
              className="field pl-9"
              maxLength={300}
              placeholder="Ej.: caída de tensión máxima en alumbrado"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
          </div>
          {results.data?.warnings.map((item) => (
            <Notice key={item} tone="amber">
              {item}
            </Notice>
          ))}
          <ul className="space-y-2">
            {(results.data?.evidence ?? []).map((item) => (
              <li key={item.id} className="rounded-lg border border-edge bg-deep p-3">
                <p className="text-xs font-medium text-electric">
                  {item.id} · {item.citation}
                </p>
                <p className="mt-1 text-xs text-mist">{item.title}</p>
                <p className="mt-2 text-sm text-slate-300">{item.excerpt}</p>
              </li>
            ))}
            {query.trim().length >= 2 && results.data?.evidence.length === 0 ? (
              <li className="text-sm text-mist">Sin resultados. No se inventa ninguna referencia.</li>
            ) : null}
          </ul>
        </div>
      </Card>
    </div>
  );
}
