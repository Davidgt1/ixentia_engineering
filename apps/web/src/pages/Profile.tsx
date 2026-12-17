import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";
import { ApiError, api, type Me, type Workspace } from "../lib/api";
import { useMe, useWorkspaces } from "../lib/queries";
import { Button } from "../components/ui/button";
import { Card, CardHeader } from "../components/ui/card";

const WRITERS = new Set(["admin", "engineer"]);

export function ProfilePage({ onOpened }: { onOpened: (id: string) => Promise<void> }) {
  const client = useQueryClient();
  const me = useMe();
  const workspaces = useWorkspaces();
  const canWrite = WRITERS.has(me.data?.role ?? "");

  return (
    <section className="flex flex-col gap-3">
      <div className="flex items-baseline justify-between gap-3">
        <h1 className="text-xl font-semibold text-white">Perfil</h1>
        <p className="eyebrow">Cuenta</p>
      </div>
      <div className="grid content-start gap-3 xl:grid-cols-2">
        <AccountForm me={me.data} onSaved={() => client.invalidateQueries({ queryKey: ["me"] })} />
        <PasswordForm />
        <WorkspaceForm
          items={workspaces.data ?? []}
          canWrite={canWrite}
          onChanged={() => client.invalidateQueries({ queryKey: ["workspaces"] })}
          onOpened={onOpened}
        />
      </div>
    </section>
  );
}

function AccountForm({ me, onSaved }: { me: Me | undefined; onSaved: () => void }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setName(me?.display_name ?? "");
    setEmail(me?.email ?? "");
  }, [me?.display_name, me?.email]);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setNote("");
    try {
      await api("/api/v1/auth/profile", {
        method: "POST",
        body: JSON.stringify({ display_name: name.trim(), email: email.trim(), current_password: password }),
      });
      setPassword("");
      setNote("Perfil actualizado.");
      onSaved();
    } catch (caught) {
      setNote(caught instanceof ApiError && caught.status === 409 ? "Ese usuario ya está en uso." : "No se ha podido guardar el perfil.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card>
      <CardHeader className="px-4 pt-3" title="Datos de la cuenta" subtitle="El usuario es el correo con el que entras." />
      <form className="grid gap-2 px-4 pb-3 pt-2" onSubmit={(event) => void save(event)}>
        <label className="text-sm text-mist">
          Nombre
          <input className="field mt-1 !py-1.5" maxLength={200} value={name} onChange={(event) => setName(event.target.value)} />
        </label>
        <label className="text-sm text-mist">
          Usuario
          <input className="field mt-1 !py-1.5" type="email" maxLength={320} value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="username" />
        </label>
        <label className="text-sm text-mist">
          Contraseña actual
          <input className="field mt-1 !py-1.5" type="password" maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" />
        </label>
        <div className="flex items-center gap-3">
          <Button className="!py-1.5" type="submit" disabled={busy || name.trim().length < 1 || email.trim().length < 3 || password.length < 1}>
            Guardar perfil
          </Button>
          {note ? <p className="text-xs text-mist">{note}</p> : null}
        </div>
      </form>
    </Card>
  );
}

function PasswordForm() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [again, setAgain] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  const save = async (event: FormEvent) => {
    event.preventDefault();
    if (next !== again) {
      setNote("Las contraseñas nuevas no coinciden.");
      return;
    }
    setBusy(true);
    setNote("");
    try {
      await api("/api/v1/auth/password", {
        method: "POST",
        body: JSON.stringify({ current_password: current, new_password: next }),
      });
      setCurrent("");
      setNext("");
      setAgain("");
      setNote("Contraseña actualizada.");
    } catch (caught) {
      setNote(caught instanceof ApiError && caught.status === 422 ? "La nueva contraseña necesita 12 caracteres, con letras y números." : "No se ha podido cambiar la contraseña.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card>
      <CardHeader className="px-4 pt-3" title="Contraseña" subtitle="Hace falta la contraseña actual." />
      <form className="grid gap-2 px-4 pb-3 pt-2" onSubmit={(event) => void save(event)}>
        <label className="text-sm text-mist">
          Contraseña actual
          <input className="field mt-1 !py-1.5" type="password" maxLength={128} value={current} onChange={(event) => setCurrent(event.target.value)} autoComplete="current-password" />
        </label>
        <label className="text-sm text-mist">
          Contraseña nueva
          <input className="field mt-1 !py-1.5" type="password" maxLength={128} value={next} onChange={(event) => setNext(event.target.value)} autoComplete="new-password" />
        </label>
        <label className="text-sm text-mist">
          Repite la contraseña nueva
          <input className="field mt-1 !py-1.5" type="password" maxLength={128} value={again} onChange={(event) => setAgain(event.target.value)} autoComplete="new-password" />
        </label>
        <div className="flex items-center gap-3">
          <Button className="!py-1.5" type="submit" disabled={busy || current.length < 1 || next.length < 12 || again.length < 12}>
            Cambiar contraseña
          </Button>
          {note ? <p className="text-xs text-mist">{note}</p> : null}
        </div>
      </form>
    </Card>
  );
}

function WorkspaceForm({
  items,
  canWrite,
  onChanged,
  onOpened,
}: {
  items: Workspace[];
  canWrite: boolean;
  onChanged: () => void;
  onOpened: (id: string) => Promise<void>;
}) {
  const [name, setName] = useState("");
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  const create = async (event: FormEvent) => {
    event.preventDefault();
    const next = name.trim();
    if (next.length < 1) {
      return;
    }
    setBusy(true);
    setNote("");
    try {
      await api<Workspace>("/api/v1/auth/workspaces", { method: "POST", body: JSON.stringify({ name: next }) });
      setName("");
      setNote("Workspace creado. Ábrelo cuando quieras entrar.");
      onChanged();
    } catch {
      setNote("No se ha podido crear el workspace.");
    } finally {
      setBusy(false);
    }
  };

  const rename = async (item: Workspace) => {
    const next = (drafts[item.id] ?? item.name).trim();
    if (next.length < 1 || next === item.name) {
      return;
    }
    setBusy(true);
    setNote("");
    try {
      await api(`/api/v1/auth/workspaces/${item.id}/name`, { method: "POST", body: JSON.stringify({ name: next }) });
      setNote("Nombre actualizado.");
      onChanged();
    } catch {
      setNote("No se ha podido renombrar el workspace.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="xl:col-span-2">
      <CardHeader
        className="px-4 pt-3"
        title="Workspaces"
        subtitle="Cada workspace es un espacio aislado. El proyecto nuevo se crea en el que tengas abierto."
      />
      <ul className="mt-2 grid content-start gap-2 px-4 sm:grid-cols-2">
        {items.map((item) => (
          <li key={item.id} className="flex items-end gap-2">
            <label className="min-w-0 flex-1 text-sm text-mist">
              {item.current ? "Abierto ahora" : "Workspace"}
              <input
                className="field mt-1 !py-1.5"
                maxLength={200}
                value={drafts[item.id] ?? item.name}
                disabled={!canWrite}
                onChange={(event) => setDrafts((current) => ({ ...current, [item.id]: event.target.value }))}
              />
            </label>
            {canWrite ? (
              <Button className="!py-1.5" type="button" variant="outline" disabled={busy} onClick={() => void rename(item)}>
                Guardar nombre
              </Button>
            ) : null}
            {item.current ? null : (
              <Button className="!py-1.5" type="button" variant="outline" disabled={busy} onClick={() => void onOpened(item.id)}>
                Abrir
              </Button>
            )}
          </li>
        ))}
      </ul>
      {canWrite ? (
        <form className="flex shrink-0 items-end gap-2 px-4 pb-3 pt-2" onSubmit={(event) => void create(event)}>
          <label className="min-w-0 flex-1 text-sm text-mist">
            Nuevo workspace
            <input className="field mt-1 !py-1.5" maxLength={200} value={name} onChange={(event) => setName(event.target.value)} />
          </label>
          <Button className="!py-1.5" type="submit" disabled={busy || name.trim().length < 1}>
            Crear workspace
          </Button>
        </form>
      ) : (
        <p className="px-4 pb-3 text-xs text-mist">Solo un administrador o un ingeniero puede crear o renombrar un workspace.</p>
      )}
      {note ? <p className="px-4 pb-3 text-xs text-mist">{note}</p> : null}
    </Card>
  );
}
