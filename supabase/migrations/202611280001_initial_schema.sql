-- Her Guard account and event schema. Review retention and local legal requirements
-- before storing any real survivor or incident information.
create extension if not exists pgcrypto;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  created_at timestamptz not null default now()
);

create table if not exists public.trusted_contacts (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  name text not null,
  contact_method text,
  created_at timestamptz not null default now()
);

create table if not exists public.safety_plans (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  code_word text,
  safe_place text,
  steps text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id)
);

create table if not exists public.incidents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  incident_type text not null check (incident_type in ('message', 'link', 'note')),
  title text,
  content text,
  risk_level text check (risk_level in ('low', 'medium', 'high')),
  occurred_at timestamptz,
  created_at timestamptz not null default now()
);

create table if not exists public.events (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references public.profiles(id) on delete cascade,
  title text not null check (char_length(title) between 2 and 140),
  event_date date not null,
  venue text not null default 'Location to be announced',
  ticket_price integer not null default 0 check (ticket_price >= 0),
  attendees integer not null default 0 check (attendees >= 0),
  status text not null default 'upcoming' check (status in ('upcoming', 'past')),
  created_at timestamptz not null default now()
);

create index if not exists trusted_contacts_user_id_idx on public.trusted_contacts(user_id);
create index if not exists safety_plans_user_id_idx on public.safety_plans(user_id);
create index if not exists incidents_user_id_created_at_idx on public.incidents(user_id, created_at desc);
create index if not exists events_user_id_event_date_idx on public.events(user_id, event_date);

alter table public.profiles enable row level security;
alter table public.trusted_contacts enable row level security;
alter table public.safety_plans enable row level security;
alter table public.incidents enable row level security;
alter table public.events enable row level security;

create policy "Users manage own profile" on public.profiles
  for all to authenticated using ((select auth.uid()) = id) with check ((select auth.uid()) = id);
create policy "Users manage own trusted contacts" on public.trusted_contacts
  for all to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "Users manage own safety plan" on public.safety_plans
  for all to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "Users manage own incidents" on public.incidents
  for all to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "Users read own events" on public.events
  for select to authenticated using ((select auth.uid()) = user_id);
create policy "Users create own events" on public.events
  for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "Users delete own events" on public.events
  for delete to authenticated using ((select auth.uid()) = user_id);

-- Application tables are available only to signed-in clients; RLS still limits
-- every operation to rows belonging to the authenticated user.
grant usage on schema public to authenticated;
grant select, insert, update, delete on public.profiles to authenticated;
grant select, insert, update, delete on public.trusted_contacts to authenticated;
grant select, insert, update, delete on public.safety_plans to authenticated;
grant select, insert, update, delete on public.incidents to authenticated;
grant select, insert, delete on public.events to authenticated;

-- Create a minimal profile for new authenticated users; do not copy auth metadata
-- into application tables without an explicit product and consent requirement.
create schema if not exists private;

create or replace function private.handle_new_user()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id) values (new.id) on conflict (id) do nothing;
  return new;
end;
$$;
revoke all on function private.handle_new_user() from public, anon, authenticated, service_role;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function private.handle_new_user();
