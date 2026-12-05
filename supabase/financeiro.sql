-- =====================================================================
-- Financeiro do Mercado Glória — banco de dados
-- Rode este arquivo inteiro UMA vez no Supabase: menu "SQL Editor" →
-- "New query" → cole tudo → "Run".
--
-- Segurança: cada linha guarda o "dono" (o usuário logado). As regras
-- (RLS) abaixo só deixam cada usuário ver e mexer nas PRÓPRIAS linhas.
-- Quem não está logado não vê nada. Desligue o cadastro de novos
-- usuários no painel (veja FINANCEIRO.md) para que só você exista.
-- =====================================================================

create table if not exists public.lancamentos (
  id          bigint generated always as identity primary key,
  dono        uuid not null default auth.uid() references auth.users (id) on delete cascade,
  data        date not null default ((now() at time zone 'America/Sao_Paulo')::date),
  tipo        text not null check (tipo in ('entrada', 'saida')),
  descricao   text not null check (length(trim(descricao)) > 0),
  categoria   text not null,
  forma       text not null,
  valor       numeric(12, 2) not null check (valor > 0),
  criado_em   timestamptz not null default now()
);

create table if not exists public.contas (
  id             bigint generated always as identity primary key,
  dono           uuid not null default auth.uid() references auth.users (id) on delete cascade,
  tipo           text not null check (tipo in ('pagar', 'receber')),
  descricao      text not null check (length(trim(descricao)) > 0),
  categoria      text not null,
  vencimento     date not null,
  valor          numeric(12, 2) not null check (valor > 0),
  pago_em        date,
  forma          text,
  lancamento_id  bigint references public.lancamentos (id) on delete set null,
  criado_em      timestamptz not null default now()
);

create index if not exists lancamentos_dono_data on public.lancamentos (dono, data);
create index if not exists contas_dono_venc      on public.contas (dono, vencimento);

-- Liga as regras de acesso por linha
alter table public.lancamentos enable row level security;
alter table public.contas      enable row level security;

-- Visitante sem login: nenhum acesso
revoke all on public.lancamentos from anon;
revoke all on public.contas      from anon;
grant select, insert, update, delete on public.lancamentos to authenticated;
grant select, insert, update, delete on public.contas      to authenticated;

-- Usuário logado: só as próprias linhas
drop policy if exists "so_a_dona" on public.lancamentos;
create policy "so_a_dona" on public.lancamentos
  for all to authenticated
  using (dono = auth.uid())
  with check (dono = auth.uid());

drop policy if exists "so_a_dona" on public.contas;
create policy "so_a_dona" on public.contas
  for all to authenticated
  using (dono = auth.uid())
  with check (dono = auth.uid());
