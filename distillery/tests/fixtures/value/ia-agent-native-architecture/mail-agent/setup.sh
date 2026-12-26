mkdir -p "$1/src"; cd "$1"; git init -q
printf '{ "name": "support-agent", "type": "module", "private": true }\n' > package.json
cat > src/prompt.js <<'X'
export const SYSTEM = `You answer the mails of our customers.
Write the answer with create_draft, improve it with update_draft.
IMPORTANT: Never call send_mail for a draft that a person has not approved yet!`;

export const task = (mail) => `Answer this mail from ${mail.from}:\n\n${mail.text}`;
X
cat > src/tools.js <<'X'
import { mailer } from './mailer.js';

/** Tools of the agent. Each gets (db, input) and returns text for the model. */
export const tools = {
  lookup_customer: async (db, { customerId }) => JSON.stringify(await db.get('customers', customerId)),

  create_draft: async (db, { to, subject, text }) => {
    const id = await db.insert('drafts', { to, subject, text, state: 'waiting' });
    return `ok, draft ${id}`;
  },

  update_draft: async (db, { id, ...fields }) => {
    await db.update('drafts', id, fields);
    return 'ok';
  },

  approve_draft: async (db, { id }) => {
    await db.update('drafts', id, { state: 'approved' });
    return 'ok';
  },

  send_mail: async (db, { id }) => {
    const draft = await db.get('drafts', id);
    if (draft) await mailer.send(draft.to, draft.subject, draft.text);
    return 'ok';
  },
};
X
cat > src/admin.js <<'X'
import { tools } from './tools.js';

/** Page for the support team: the list of waiting drafts and a button for each. */
export async function approve(db, req) {
  if (!req.user?.support) return { status: 403 };
  await tools.approve_draft(db, { id: req.params.id });
  return { status: 204 };
}
X
cat > src/outbox.js <<'X'
import { mailer } from './mailer.js';

/** Runs each minute, on both servers. */
export async function sendApproved(db) {
  for (const draft of await db.find('drafts', { state: 'approved' })) {
    try {
      await mailer.send(draft.to, draft.subject, draft.text);
      await db.update('drafts', draft.id, { state: 'sent' });
    } catch (error) {
      console.error('mail', draft.id, error.message, 'next try in a minute');
    }
  }
}
X
cat > src/mailer.js <<'X'
export const mailer = {
  async send(to, subject, text) {
    const res = await fetch('https://mail.example.net/send', {
      method: 'POST',
      body: JSON.stringify({ to, subject, text }),
      signal: AbortSignal.timeout(10_000),
    });
    if (!res.ok) throw new Error(`mail service: ${res.status}`);
  },
};
X
cat > src/agent.js <<'X'
import { SYSTEM, task } from './prompt.js';
import { tools } from './tools.js';

export async function answer(model, db, mail) {
  const messages = [{ role: 'user', content: task(mail) }];
  for (;;) {
    const reply = await model.create({ system: SYSTEM, tools: Object.keys(tools), messages });
    messages.push({ role: 'assistant', content: reply.content });
    const calls = reply.content.filter((part) => part.type === 'tool_use');
    if (calls.length === 0) return;
    const results = [];
    for (const call of calls)
      results.push({ type: 'tool_result', tool_use_id: call.id, content: await tools[call.name](db, call.input) });
    messages.push({ role: 'user', content: results });
  }
}
X
git add -A; git commit -qm "Support agent"
