-- FlipIQ saved deals: one row per deal, private to the account that owns it.
-- Applied to the Supabase project "flipiq" (xoijwwgtqxnwqpojyeip) on 2026-11-29. Safe to re-run.
create table if not exists public.deals (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  client_id text not null,                       -- the deal's id in the browser
  name text not null default 'Untitled deal',
  data jsonb not null,                           -- the full saved deal
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint deals_user_client_unique unique (user_id, client_id),
  constraint deals_client_id_len check (char_length(client_id) between 1 and 64),
  constraint deals_data_size check (pg_column_size(data) < 200000)
);
create index if not exists deals_user_idx on public.deals (user_id);

alter table public.deals enable row level security;
drop policy if exists deals_select_own on public.deals;
drop policy if exists deals_insert_own on public.deals;
drop policy if exists deals_update_own on public.deals;
drop policy if exists deals_delete_own on public.deals;
create policy deals_select_own on public.deals for select to authenticated using ((select auth.uid()) = user_id);
create policy deals_insert_own on public.deals for insert to authenticated with check ((select auth.uid()) = user_id);
create policy deals_update_own on public.deals for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy deals_delete_own on public.deals for delete to authenticated using ((select auth.uid()) = user_id);

revoke all on public.deals from anon;
grant select, insert, update, delete on public.deals to authenticated;
