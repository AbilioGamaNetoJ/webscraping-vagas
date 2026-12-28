import React, { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Save } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import {
  Button,
  Input,
  Modal,
  OperationProgressBar,
  Select,
  Textarea,
} from "@/components/ui/primitives";

interface ManualJobModalProps {
  open: boolean;
  onClose: () => void;
  onCreated?: (jobId: string) => void;
}

export function ManualJobModal({ open, onClose, onCreated }: ManualJobModalProps) {
  const qc = useQueryClient();
  const [title, setTitle] = useState("");
  const [company, setCompany] = useState("");
  const [location, setLocation] = useState("Remota");
  const [modality, setModality] = useState("Remota");
  const [level, setLevel] = useState("Pleno");
  const [link, setLink] = useState("");
  const [description, setDescription] = useState("");

  const createMutation = useMutation({
    mutationFn: () =>
      api.createManualJob({
        title,
        company: company || "N/A",
        location,
        modality,
        level,
        link,
        description,
        notes: "",
      }),
    onSuccess: (job) => {
      toast.success("Vaga adicionada ao banco local.");
      qc.invalidateQueries({ queryKey: ["jobs"] });
      setTitle("");
      setCompany("");
      setLink("");
      setDescription("");
      onClose();
      onCreated?.(job.id);
    },
    onError: (err: Error) => toast.error(err.message),
  });

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Adicionar Vaga Manualmente"
      description="Cadastre uma vaga encontrada fora dos scrapers para gerar currículo ATS em LaTeX e carta personalizados."
    >
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          if (!title.trim()) return;
          createMutation.mutate();
        }}
      >
        <OperationProgressBar
          active={createMutation.isPending}
          label="Salvando vaga no banco local..."
        />

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Título da vaga *
            </label>
            <Input
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Desenvolvedor Full Stack TypeScript"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Empresa
            </label>
            <Input
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder="Nome da empresa"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Localização
            </label>
            <Input value={location} onChange={(e) => setLocation(e.target.value)} />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Modalidade
            </label>
            <Select
              value={modality}
              onChange={(e) => setModality(e.target.value)}
              className="w-full"
            >
              <option value="Remota">Remota</option>
              <option value="Híbrida">Híbrida</option>
              <option value="Presencial">Presencial</option>
            </Select>
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
              Nível
            </label>
            <Select value={level} onChange={(e) => setLevel(e.target.value)} className="w-full">
              <option value="Júnior">Júnior</option>
              <option value="Pleno">Pleno</option>
              <option value="Sênior">Sênior</option>
              <option value="Não especificado">Não especificado</option>
            </Select>
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
            Link da vaga (opcional)
          </label>
          <Input
            type="url"
            value={link}
            onChange={(e) => setLink(e.target.value)}
            placeholder="https://..."
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-medium text-[var(--ink-secondary)]">
            Descrição completa da vaga
          </label>
          <Textarea
            rows={6}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Cole aqui os requisitos, stack e responsabilidades da vaga..."
          />
        </div>

        <div className="flex justify-end gap-2 border-t border-[var(--border-hairline)] pt-4">
          <Button variant="ghost" onClick={onClose}>
            Cancelar
          </Button>
          <Button
            variant="primary"
            type="submit"
            disabled={!title.trim()}
            loading={createMutation.isPending}
            loadingLabel="Salvando..."
          >
            <Save className="h-3.5 w-3.5" strokeWidth={1.75} />
            Salvar Vaga
          </Button>
        </div>
      </form>
    </Modal>
  );
}
