mkdir -p "$1/src"; cd "$1"; git init -q
printf '{ "name": "shifts", "private": true, "dependencies": { "react": "^19.1.0", "@tanstack/react-query": "^5.80.0", "tailwindcss": "^4.1.0" } }\n' > package.json
cat > src/api.ts <<'X'
export type Person = { id: string; name: string };
export type Shift = {
  id: string;
  day: string; // YYYY-MM-DD
  role: string;
  colour: 'red' | 'green' | 'blue';
  person: Person | null;
  note: string;
};

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, { headers: { 'Content-Type': 'application/json' }, ...init });
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return res.status === 204 ? (undefined as T) : res.json();
}

export const loadShifts = (siteId: string, week: string) => call<Shift[]>(`/sites/${siteId}/shifts?week=${week}`);
export const assign = (shiftId: string, personId: string) =>
  call<void>(`/shifts/${shiftId}/person`, { method: 'PUT', body: JSON.stringify({ personId }) });
export const saveNote = (shiftId: string, note: string) =>
  call<void>(`/shifts/${shiftId}/note`, { method: 'PUT', body: JSON.stringify({ note }) });
X
cat > src/ShiftBoard.tsx <<'X'
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { loadShifts, type Person, type Shift } from './api';
import { AssignPanel } from './AssignPanel';
import { NoteForm } from './NoteForm';
import { Spinner } from './Spinner';

const dayLabel = (day: string) =>
  new Date(day).toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' });

type Props = { siteId: string; week: string; people: Person[] };

export function ShiftBoard({ siteId, week, people }: Props) {
  const [selected, setSelected] = useState<Shift | null>(null);
  const [filters, setFilters] = useState<Record<string, string>>({});
  const { data: shifts = [], error } = useQuery({
    queryKey: ['shifts', week],
    queryFn: () => loadShifts(siteId, week),
    refetchInterval: 20_000,
  });

  if (error) return <p role="alert">The board could not be loaded.</p>;
  if (shifts.length === 0) return <Spinner label="Loading shifts" />;

  const Row = ({ role }: { role: string }) => (
    <tr>
      <th scope="row">
        {role}
        <input
          aria-label={`Filter ${role}`}
          value={filters[role] ?? ''}
          onChange={(e) => setFilters({ ...filters, [role]: e.target.value })}
        />
      </th>
      {shifts
        .filter((s) => s.role === role)
        .filter((s) => (s.person?.name ?? '').toLowerCase().includes((filters[role] ?? '').toLowerCase()))
        .map((s) => (
          <td key={s.id}>
            <button type="button" className={`rounded p-2 bg-${s.colour}-100`} onClick={() => setSelected(s)}>
              {dayLabel(s.day)}: {s.person?.name ?? 'open'}
            </button>
          </td>
        ))}
    </tr>
  );

  const roles = [...new Set(shifts.map((s) => s.role))];

  return (
    <div className="grid grid-cols-[1fr_20rem] gap-4">
      <table>
        <tbody>
          {roles.map((role) => (
            <Row key={role} role={role} />
          ))}
        </tbody>
      </table>
      {selected && (
        <aside>
          <h2>
            {selected.role}, {dayLabel(selected.day)}
          </h2>
          <AssignPanel shift={selected} people={people} onDone={() => setSelected(null)} />
          <NoteForm shift={selected} onCancel={() => setSelected(null)} />
        </aside>
      )}
    </div>
  );
}
X
cat > src/AssignPanel.tsx <<'X'
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { assign, type Person, type Shift } from './api';
import { toast } from './toast';

type Props = { shift: Shift; people: Person[]; onDone: () => void };

export function AssignPanel({ shift, people, onDone }: Props) {
  const client = useQueryClient();
  const change = useMutation({
    mutationFn: (person: Person) => assign(shift.id, person.id),
    onSuccess: async (_, person) => {
      await client.invalidateQueries({ queryKey: ['shifts'] });
      toast(`${person.name} was assigned`);
      onDone();
    },
  });

  return (
    <ul>
      {people.map((p) => (
        <li key={p.id}>
          <button type="button" aria-pressed={shift.person?.id === p.id} onClick={() => change.mutate(p)}>
            {p.name} {change.isPending && change.variables.id === p.id ? '…' : ''}
          </button>
        </li>
      ))}
      {change.isError && <li role="alert">{change.variables.name} could not be assigned.</li>}
    </ul>
  );
}
X
cat > src/NoteForm.tsx <<'X'
import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { saveNote, type Shift } from './api';

export function NoteForm({ shift, onCancel }: { shift: Shift; onCancel: () => void }) {
  const [note, setNote] = useState(shift.note);
  const client = useQueryClient();
  const save = useMutation({
    mutationFn: () => saveNote(shift.id, note),
    onSuccess: () => client.invalidateQueries({ queryKey: ['shifts'] }),
  });

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        save.mutate();
      }}
    >
      <label>
        Note
        <textarea value={note} onChange={(e) => setNote(e.target.value)} />
      </label>
      <button disabled={save.isPending}>Save</button>
      <button onClick={onCancel}>Cancel</button>
      {save.isError && <p role="alert">The note was not saved.</p>}
    </form>
  );
}
X
printf 'export const Spinner = ({ label }: { label: string }) => <p role="status">{label}</p>;\n' > src/Spinner.tsx
printf 'export function toast(text: string) {\n  window.dispatchEvent(new CustomEvent("toast", { detail: text }));\n}\n' > src/toast.ts
git add -A; git commit -qm "Shift board"
