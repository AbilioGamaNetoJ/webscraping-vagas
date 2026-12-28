import React, { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Eye, FileUp, Plus, Save, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { KnowledgeDocument } from "@/lib/types";
import { Badge, Button, Input, Modal, Select, Textarea } from "@/components/ui/primitives";

const DOC_TYPES: Record<string, string> = {
  ai_rules: "Regras da IA & ATS",
  resume_base_pt: "Currículo Base (PT)",
  resume_base_en: "Currículo Base (EN)",
  persona_base: "Persona Factual",
  questionnaire: "Questionário",
  resume_upload: "Anexo (PDF/DOCX/MD)",
  other: "Nota / Extra",
};

export function KnowledgePage() {
  const qc = useQueryClient();
  const { data: docs = [], isLoading } = useQuery({
    queryKey: ["knowledge"],
    queryFn: api.listKnowledge,
  });

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [docType, setDocType] = useState("other");
  const [content, setContent] = useState("");
  const [showContextModal, setShowContextModal] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const activeDoc: KnowledgeDocument | undefined =
    docs.find((d) => d.id === selectedId) || docs[0];

  useEffect(() => {
    if (activeDoc) {
      setTitle(activeDoc.title);
      setDocType(activeDoc.doc_type);
      setContent(activeDoc.content_text);
    }
  }, [activeDoc?.id]);

  const { data: contextPreview } = useQuery({
    queryKey: ["knowledge-preview"],
    queryFn: api.previewContext,
    enabled: showContextModal,
  });

  const updateMutation = useMutation({
    mutationFn: (payload: { id: string; data: Partial<{ title: string; doc_type: string; content_text: string; is_active: boolean }> }) =>
      api.updateKnowledgeDoc(payload.id, payload.data),
    onSuccess: () => {
      toast.success("Base de conhecimento atualizada.");
      qc.invalidateQueries({ queryKey: ["knowledge"] });
      qc.invalidateQueries({ queryKey: ["knowledge-preview"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      api.createKnowledgeDoc({
        title: "Novo documento de contexto",
        doc_type: "other",
        content_text: "",
        is_active: true,
      }),
    onSuccess: (created) => {
      setSelectedId(created.id);
      toast.success("Documento criado.");
      qc.invalidateQueries({ queryKey: ["knowledge"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => api.uploadKnowledgeFile(file),
    onSuccess: (created) => {
      setSelectedId(created.id);
      toast.success(`Arquivo "${created.original_filename}" importado e texto extraído.`);
      qc.invalidateQueries({ queryKey: ["knowledge"] });
    },
    onError: (err: Error) => toast.error(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteKnowledgeDoc(id),
    onSuccess: () => {
      setSelectedId(null);
      toast.success("Documento removido.");
      qc.invalidateQueries({ queryKey: ["knowledge"] });
    },
  });

  const activeCount = docs.filter((d) => d.is_active).length;

  return (
    <div className="mx-auto max-w-[1400px] px-6 py-6 space-y-5">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[var(--border-hairline)] pb-4">
        <div>
          <h1 className="font-display text-2xl font-semibold tracking-[-0.02em] text-[var(--ink-primary)]">
            Base de conhecimento do candidato
          </h1>
          <p className="mt-1 text-xs text-[var(--ink-secondary)]">
            Documentos marcados como ativos alimentam a IA na criação de currículos ATS em LaTeX e cartas.{" "}
            <strong className="font-mono-data text-[var(--ink-primary)]">
              {activeCount}/{docs.length} ativos
            </strong>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.md,.txt"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) uploadMutation.mutate(file);
              e.target.value = "";
            }}
          />
          <Button variant="secondary" onClick={() => setShowContextModal(true)}>
            <Eye className="h-4 w-4" strokeWidth={1.75} />
            Ver contexto enviado à IA
          </Button>
          <Button
            variant="secondary"
            disabled={uploadMutation.isPending}
            onClick={() => fileInputRef.current?.click()}
          >
            <FileUp className="h-4 w-4" strokeWidth={1.75} />
            {uploadMutation.isPending ? "Extraindo..." : "Anexar PDF / DOCX / MD"}
          </Button>
          <Button variant="primary" onClick={() => createMutation.mutate()}>
            <Plus className="h-4 w-4" strokeWidth={1.75} />
            Novo texto
          </Button>
        </div>
      </header>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Document list */}
        <div className="lg:col-span-4 space-y-1.5">
          {isLoading ? (
            <p className="text-xs text-[var(--ink-muted)]">Carregando documentos...</p>
          ) : (
            docs.map((doc) => {
              const selected = doc.id === activeDoc?.id;
              return (
                <div
                  key={doc.id}
                  onClick={() => setSelectedId(doc.id)}
                  className={`rounded-[2px] border p-3 cursor-pointer transition-[background-color,border-color] duration-150 ${
                    selected
                      ? "border-[var(--accent-primary)] bg-[var(--bg-surface)]"
                      : "border-[var(--border-hairline)] bg-[var(--bg-surface)]/70 hover:bg-[var(--bg-surface)]"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-[13px] font-semibold text-[var(--ink-primary)] truncate">
                        {doc.title}
                      </div>
                      <div className="mt-1 flex items-center gap-1.5">
                        <Badge tone="neutral">{DOC_TYPES[doc.doc_type] || doc.doc_type}</Badge>
                        <span className="font-mono-data text-[11px] text-[var(--ink-muted)]">
                          {doc.content_text.length.toLocaleString("pt-BR")} chars
                        </span>
                      </div>
                    </div>

                    <label
                      onClick={(e) => e.stopPropagation()}
                      className="inline-flex items-center gap-1.5 text-[11px] font-medium text-[var(--ink-secondary)] cursor-pointer shrink-0"
                    >
                      <input
                        type="checkbox"
                        checked={doc.is_active}
                        onChange={(e) =>
                          updateMutation.mutate({
                            id: doc.id,
                            data: { is_active: e.target.checked },
                          })
                        }
                        className="accent-[var(--accent-primary)]"
                      />
                      {doc.is_active ? "Ativo" : "Inativo"}
                    </label>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Document editor */}
        <div className="lg:col-span-8">
          {activeDoc ? (
            <div className="rounded-[2px] border border-[var(--border-hairline)] bg-[var(--bg-surface)] p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-hairline)] pb-3">
                <div className="flex flex-1 flex-wrap items-center gap-2.5">
                  <Input
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="min-w-[240px] flex-1 font-semibold"
                  />
                  <Select value={docType} onChange={(e) => setDocType(e.target.value)}>
                    {Object.entries(DOC_TYPES).map(([k, lbl]) => (
                      <option key={k} value={k}>
                        {lbl}
                      </option>
                    ))}
                  </Select>
                </div>

                <div className="flex items-center gap-2">
                  <Button
                    size="sm"
                    variant="danger"
                    onClick={() => {
                      if (window.confirm(`Excluir "${activeDoc.title}"?`)) {
                        deleteMutation.mutate(activeDoc.id);
                      }
                    }}
                  >
                    <Trash2 className="h-3.5 w-3.5" strokeWidth={1.75} />
                  </Button>
                  <Button
                    size="sm"
                    variant="primary"
                    disabled={updateMutation.isPending}
                    onClick={() =>
                      updateMutation.mutate({
                        id: activeDoc.id,
                        data: { title, doc_type: docType, content_text: content },
                      })
                    }
                  >
                    <Save className="h-3.5 w-3.5" strokeWidth={1.75} />
                    Salvar alterações
                  </Button>
                </div>
              </div>

              {activeDoc.original_filename && (
                <div className="text-xs text-[var(--ink-secondary)]">
                  Arquivo original: <span className="font-mono-data">{activeDoc.original_filename}</span>
                </div>
              )}

              <Textarea
                rows={22}
                value={content}
                onChange={(e) => setContent(e.target.value)}
                className="font-mono-data text-[12.5px] leading-relaxed"
                placeholder="Cole ou edite o conteúdo textual deste documento..."
              />
            </div>
          ) : (
            <div className="rounded-[2px] border border-dashed border-[var(--border-strong)] p-12 text-center text-sm text-[var(--ink-muted)]">
              Selecione um documento à esquerda para editar.
            </div>
          )}
        </div>
      </div>

      <Modal
        open={showContextModal}
        onClose={() => setShowContextModal(false)}
        title="Contexto consolidado enviado à IA"
        description="Exatamente o bloco de regras e documentos ativos que a IA recebe ao preparar currículos e cartas."
        maxWidth="max-w-4xl"
      >
        {contextPreview ? (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <Badge tone="accent">{contextPreview.active_documents.length} documentos ativos</Badge>
              <Badge tone="neutral" className="font-mono-data">
                Questionário: {contextPreview.questionnaire_answered}/{contextPreview.questionnaire_total} respondidas
              </Badge>
              <Badge tone="neutral" className="font-mono-data">
                {contextPreview.total_chars.toLocaleString("pt-BR")} caracteres
              </Badge>
            </div>
            <pre className="max-h-[60vh] overflow-y-auto whitespace-pre-wrap rounded-[2px] border border-[var(--border-hairline)] bg-[var(--bg-canvas)] p-4 font-mono-data text-xs leading-relaxed">
              {`${contextPreview.rules}\n\n==============================\n\n${contextPreview.context}`}
            </pre>
          </div>
        ) : (
          <p className="py-8 text-center text-sm text-[var(--ink-muted)]">Montando preview...</p>
        )}
      </Modal>
    </div>
  );
}
