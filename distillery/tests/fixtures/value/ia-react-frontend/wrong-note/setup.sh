mkdir -p "$1/src"; cd "$1"; git init -q
printf '{ "name": "recipes", "private": true, "dependencies": { "react": "^19.1.0", "react-router": "^7.6.0" } }\n' > package.json
cat > src/api.ts <<'X'
export type Recipe = { id: string; title: string; text: string; version: number };

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(String(res.status));
  return res.json();
}

export const getRecipe = (id: string) => fetch(`/api/recipes/${id}`).then(json<Recipe>);

/** The server tidies the text (units, blank lines) and answers with the stored recipe. */
export const putRecipe = (r: Recipe) =>
  fetch(`/api/recipes/${r.id}`, { method: 'PUT', body: JSON.stringify(r) }).then(json<Recipe>);

/** Reads a photographed recipe. Takes up to two minutes. */
export const readPhoto = (file: File) =>
  fetch('/api/photo', { method: 'POST', body: file }).then(json<{ text: string }>);
X
cat > src/RecipePage.tsx <<'X'
import { NavLink, useParams } from 'react-router';
import { RecipeEditor } from './RecipeEditor';

export function RecipePage({ ids }: { ids: string[] }) {
  const { id = ids[0] } = useParams();
  return (
    <main>
      <nav>
        {ids.map((other) => (
          <NavLink key={other} to={`/recipes/${other}`}>
            {other}
          </NavLink>
        ))}
      </nav>
      <RecipeEditor id={id} />
    </main>
  );
}
X
cat > src/RecipeEditor.tsx <<'X'
import { useEffect, useState } from 'react';
import { getRecipe, putRecipe, readPhoto, type Recipe } from './api';
import { toast } from './toast';

export function RecipeEditor({ id }: { id: string }) {
  const [draft, setDraft] = useState<Recipe | null>(null);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setDraft(null);
    setDirty(false);
    getRecipe(id).then(setDraft, () => toast('The recipe could not be loaded'));
  }, [id]);

  async function save() {
    if (!draft) return;
    setBusy(true);
    try {
      const saved = await putRecipe(draft);
      setDraft(saved);
      setDirty(false);
      toast('Saved');
    } catch {
      toast('Not saved. Please try again.');
    } finally {
      setBusy(false);
    }
  }

  async function importPhoto(file: File) {
    try {
      const { text } = await readPhoto(file);
      setDraft((d) => d && { ...d, text: `${d.text}\n${text}` });
      setDirty(true);
    } catch {
      toast('The photo could not be read');
    }
  }

  if (!draft) return <p role="status">Loading</p>;

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        void save();
      }}
    >
      <input
        aria-label="Title"
        value={draft.title}
        onChange={(e) => {
          setDraft({ ...draft, title: e.target.value });
          setDirty(true);
        }}
      />
      <textarea
        aria-label="Recipe"
        value={draft.text}
        onChange={(e) => {
          setDraft({ ...draft, text: e.target.value });
          setDirty(true);
        }}
      />
      <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && void importPhoto(e.target.files[0])} />
      <button type="submit" disabled={busy || !dirty}>
        Save
      </button>
    </form>
  );
}
X
printf 'export function toast(text: string) {\n  window.dispatchEvent(new CustomEvent("toast", { detail: text }));\n}\n' > src/toast.ts
git add -A; git commit -qm "Recipes"
