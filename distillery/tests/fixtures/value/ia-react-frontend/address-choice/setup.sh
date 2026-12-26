mkdir -p "$1/src"; cd "$1"; git init -q
printf '{ "name": "order", "private": true, "dependencies": { "react": "^19.1.0", "react-router": "^7.6.0", "@tanstack/react-query": "^5.80.0" } }\n' > package.json
cat > README.md <<'X'
# Order page

Steps: Basket, Payment, ShipTo. A step gets `orderDraftId` and calls `onNext`.
People manage their addresses under /addresses, usually in a second tab. Carriers
switch addresses to `deliverable: false` at any time (strikes, closed parcel shops).
Without any address the step links to /addresses.
X
cat > src/api.ts <<'X'
import { useQuery } from '@tanstack/react-query';

export type Address = { id: string; lines: string[]; deliverable: boolean };
export type AddressBook = { addresses: Address[]; defaultId: string | null };

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(String(res.status));
  return res.json();
}

export const useAddresses = () =>
  useQuery({
    queryKey: ['addresses'],
    queryFn: () => fetch('/api/addresses').then(json<AddressBook>),
    refetchInterval: 15_000,
  });

export const useCards = () =>
  useQuery({ queryKey: ['cards'], queryFn: () => fetch('/api/cards').then(json<{ id: string; label: string }[]>) });

export const chooseCard = (orderDraftId: string, cardId: string) =>
  fetch(`/api/drafts/${orderDraftId}/card`, { method: 'PUT', body: JSON.stringify({ cardId }) }).then(json<unknown>);

/**
 * Places the order and takes the money. Two calls with the same key are one
 * order; the server answers the second with the first order.
 */
export const placeOrder = (orderDraftId: string, addressId: string, key: string) =>
  fetch(`/api/drafts/${orderDraftId}/order`, {
    method: 'POST',
    headers: { 'Idempotency-Key': key },
    body: JSON.stringify({ addressId }),
  }).then(json<{ orderId: string }>);
X
cat > src/Payment.tsx <<'X'
import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { chooseCard, useCards } from './api';
import { Notice, Spinner } from './ui';

type Props = { orderDraftId: string; onNext: () => void };

export function Payment({ orderDraftId, onNext }: Props) {
  const cards = useCards();
  const [cardId, setCardId] = useState<string | null>(null);
  const choose = useMutation({ mutationFn: (id: string) => chooseCard(orderDraftId, id), onSuccess: onNext });

  if (cards.isPending) return <Spinner label="Loading cards" />;
  if (cards.isError) return <Notice>Your cards could not be loaded.</Notice>;

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (cardId) choose.mutate(cardId);
      }}
    >
      <fieldset disabled={choose.isPending}>
        <legend>Payment</legend>
        {cards.data.map((card) => (
          <label key={card.id}>
            <input type="radio" name="card" checked={cardId === card.id} onChange={() => setCardId(card.id)} />
            {card.label}
          </label>
        ))}
        <button type="submit" disabled={!cardId}>
          Continue
        </button>
      </fieldset>
      {choose.isError && <Notice>That did not work. Please try again.</Notice>}
    </form>
  );
}
X
cat > src/ui.tsx <<'X'
import type { ReactNode } from 'react';

export const Spinner = ({ label }: { label: string }) => <p role="status">{label}</p>;
export const Notice = ({ children }: { children: ReactNode }) => <p role="alert">{children}</p>;
X
git add -A; git commit -qm "Order page"
